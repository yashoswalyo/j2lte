"""Compile a small J2 Bluetooth host using BTstack's POSIX H4 port."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import tarfile

BASE = Path(__file__).resolve().parents[1]
REV = "51e11ce3692abfe31b4ee3d66cffdeb1ae1626f2"
SHA = "3545d8c5230589ed90a24abcfc92abc7258d1666575df620087737b5acf9d319"
FIRMWARE = "c061e8650bd2ad98f41847537f5249f8ba4b773c0f0c64991e557db539c30208"
SOURCES = {
    "src": (
        "ad_parser btstack_crypto btstack_hid_parser btstack_linked_list btstack_memory "
        "btstack_memory_pool btstack_ring_buffer btstack_run_loop btstack_tlv btstack_util "
        "hci hci_cmd hci_dump hci_event hci_event_builder hci_transport_h4 l2cap l2cap_signaling"
    ),
    "src/ble": "att_db att_db_util att_dispatch att_server gatt_client gatt_service_client le_device_db_tlv sm",
    "src/ble/gatt-service": "hids_host",
    "src/classic": "btstack_link_key_db_tlv hid_host sdp_client sdp_server sdp_util",
    "platform/posix": "btstack_run_loop_posix btstack_tlv_posix btstack_uart_posix",
    "chipset/bcm": "btstack_chipset_bcm",
    "3rd-party/micro-ecc": "uECC",
    "3rd-party/rijndael": "rijndael",
}


def compile_bt(sysroot, libc, download, alpine):
    tar = download("btstack-1.8.3.tar.gz",
                   f"https://codeload.github.com/bluekitchen/btstack/tar.gz/{REV}", SHA)
    directories = (*SOURCES, "3rd-party/tinydir")
    src = BASE / "build" / f"btstack-{REV}"
    if not (src / ".complete").exists():
        prefixes = tuple(f"{src.name}/{d}/" for d in directories)
        with tarfile.open(tar) as archive:
            members = (m for m in archive if m.isfile() and
                       (m.name.startswith(prefixes) or m.name == f"{src.name}/LICENSE"))
            archive.extractall(src.parent, members=members, filter="data")
        (src / ".complete").touch()

    rt = "compiler-rt-23.1.6-r0.apk"
    package = download(rt, alpine + rt,
                       "2204be54e4a7b85476465808fe31b2a158582c9638ea09a374f5518c9e0b90f6")
    obj = sysroot.parent / "bt-objects"
    obj.mkdir(exist_ok=True)
    builtins = obj / "builtins.a"
    with tarfile.open(package, ignore_zeros=True) as archive:
        member = next(m for m in archive if m.name.endswith("/libclang_rt.builtins-armhf.a"))
        builtins.write_bytes(archive.extractfile(member).read())

    cc = ["clang", "--target=armv7-alpine-linux-musleabihf", f"--sysroot={sysroot}",
          "-mcpu=cortex-a7", "-mfpu=vfpv3-d16"]
    flags = ["-Os", "-ffunction-sections", "-fdata-sections", f"-I{BASE / 'bt'}",
             *(f"-I{src / d}" for d in directories)]

    def compile_file(source):
        output = obj / (source.stem + ".o")
        checks = ["-Wall", "-Wextra", "-Werror"] if source.parent == BASE / "bt" else []
        subprocess.run([*cc, *flags, *checks, "-c", source, "-o", output], check=True)
        return output

    files = [src / sub / (name + ".c") for sub, names in SOURCES.items() for name in names.split()]
    files.append(BASE / "bt/keyboard.c")
    with ThreadPoolExecutor(max_workers=5) as pool:
        objects = list(pool.map(compile_file, files))

    lib = sysroot / "usr/lib"
    out = obj / "j2-keyboard"
    subprocess.run([
        *cc, "-fuse-ld=lld", "-nostdlib", "-no-pie", "-Wl,--gc-sections,-s",
        "-Wl,--dynamic-linker=/lib/ld-musl-armhf.so.1", lib / "crt1.o", lib / "crti.o",
        *objects, builtins, libc, lib / "crtn.o", "-o", out,
    ], check=True)
    return out, src
