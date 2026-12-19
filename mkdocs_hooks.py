"""Reuse both repository READMEs without publishing the whole working tree."""
import posixpath
import re
from pathlib import Path

from mkdocs.structure.files import File

ROOT = Path(__file__).parent
READMES = {"README.md": "index.md", "nura/README.md": "usage.md"}


def on_files(files, config):
    for source, page in READMES.items():
        files.append(File.generated(config, page, abs_src_path=str(ROOT / source)))


def on_page_markdown(markdown, page, config, files):
    """Keep guide links local and send links to source files to GitHub."""
    source = Path(page.file.abs_src_path).relative_to(ROOT).as_posix()

    # The theme supplies its own H1 above the page content.
    if markdown.startswith("# "):
        heading, _, markdown = markdown.partition("\n")
        page.meta.setdefault("title", heading[2:].strip())

    def rewrite(match):
        target, fragment = match.groups()
        path = posixpath.normpath(posixpath.join(posixpath.dirname(source), target))
        if path.startswith("docs/"):
            url = path.removeprefix("docs/")
        elif path in READMES:
            url = READMES[path]
        elif (ROOT / path).is_file():
            url = f"{config.repo_url}/blob/main/{path}"
        else:
            return match.group()
        return f"]({url}{fragment or ''})"

    return re.sub(r"\]\((?![a-z]+:|/)([^\s#)]+)(#[^)]*)?\)", rewrite, markdown)
