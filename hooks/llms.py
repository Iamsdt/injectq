"""MkDocs hook: publish raw, machine-readable files for AI agents.

Writes to the site root after the build:
  skill.md, prompt.md, llms.txt, llms-full.txt
llms.txt and llms-full.txt are generated from the nav, so they do not go stale.
"""

import re
import shutil
from pathlib import Path

_pages = []

SUMMARY = (
    "InjectQ is a fast, type-safe dependency injection library for Python "
    "(3.10+). It supports sync and async code, singleton, transient and "
    "request scopes, modules, validation, test overrides, and FastAPI, FastMCP "
    "and Taskiq integrations."
)

_FM = re.compile(r"\A---\s*\n.*?\n---\s*\n", re.S)


def _strip_front_matter(text):
    return _FM.sub("", text, count=1).lstrip("\n")


def _first_paragraph(text):
    para = []
    in_code = False
    for line in text.splitlines():
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        s = line.strip()
        if not s:
            if para:
                break
            continue
        if s.startswith(("#", "!", "[!", "|", "-", "*", "<", ">")):
            if para:
                break
            continue
        para.append(s)
    out = " ".join(para)
    out = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", out)
    return out.replace("`", "")


def _clip(text, limit=220):
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    return text[: limit - 1].rsplit(" ", 1)[0].rstrip(",;:") + "..."


def on_nav(nav, config, files):
    _pages.clear()
    _pages.extend(nav.pages)
    return nav


def _abs_url(config, path):
    return config["site_url"].rstrip("/") + "/" + path.lstrip("/")


def on_post_build(config):
    site_dir = Path(config["site_dir"])
    docs_dir = Path(config["docs_dir"])
    site_name = "InjectQ"

    # Raw copies.
    shutil.copyfile(docs_dir / "skill.md", site_dir / "skill.md")
    shutil.copyfile(docs_dir / "prompt.md", site_dir / "prompt.md")

    entries = []
    for page in _pages:
        raw = Path(page.file.abs_src_path).read_text(encoding="utf-8")
        body = _strip_front_matter(raw)
        desc = page.meta.get("description") or _first_paragraph(
            re.sub(r"^#\s.*\n", "", body, count=1)
        )
        title = page.meta.get("title") or page.title
        url = _abs_url(config, page.url) if page.url else config["site_url"]
        entries.append((page, title, url, _clip(desc), body))

    # llms.txt (llmstxt.org format)
    lines = [f"# {site_name}", "", f"> {SUMMARY}", ""]
    lines += [
        "Start with skill.md: it is the authoritative guide for coding agents. "
        "Use prompt.md for a ready-made instruction, and llms-full.txt for the "
        "full documentation in one file.",
        "",
        "## For AI agents",
        "",
        f"- [skill.md]({_abs_url(config, 'skill.md')}): Raw guide for coding agents: recommended structure, API, pitfalls and limitations",
        f"- [prompt.md]({_abs_url(config, 'prompt.md')}): Short instruction file: install, follow skill.md, build, verify",
        f"- [llms-full.txt]({_abs_url(config, 'llms-full.txt')}): All documentation pages as one markdown file",
        "",
    ]
    # Group by top-level nav section.
    sections = {}
    order = []
    for page, title, url, desc, _ in entries:
        parent = page.parent
        while parent is not None and parent.parent is not None:
            parent = parent.parent
        name = parent.title if parent is not None else "Docs"
        if name not in sections:
            sections[name] = []
            order.append(name)
        sections[name].append(f"- [{title}]({url}): {desc}")
    for name in order:
        lines += [f"## {name}", ""] + sections[name] + [""]
    lines += [
        "## Optional",
        "",
        "- [GitHub repository](https://github.com/Iamsdt/injectq): Source code and issues",
        "- [PyPI package](https://pypi.org/project/injectq/): Releases and install metadata",
        "",
    ]
    (site_dir / "llms.txt").write_text("\n".join(lines), encoding="utf-8")

    # llms-full.txt
    parts = [f"# {site_name}\n\n> {SUMMARY}\n"]
    for _, title, url, _, body in entries:
        parts.append(f"---\n\n# {title}\n\nSource: {url}\n\n{body.rstrip()}\n")
    (site_dir / "llms-full.txt").write_text("\n".join(parts), encoding="utf-8")
