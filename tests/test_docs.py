"""Documentation lives in several places, so its links have to be checked.

The field packs each carry a README, and the top-level README links to them. A move or a rename
would otherwise leave a dead link that renders fine in a diff and breaks for a reader.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
from conftest import REPO

LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
FENCE = re.compile(r"```.*?```", re.DOTALL)
EXTERNAL = ("http://", "https://", "mailto:", "#")


def markdown_files() -> list[Path]:
    roots = [REPO / "README.md", REPO / "docs", REPO / "domains"]
    found: list[Path] = []
    for root in roots:
        if root.is_file():
            found.append(root)
        else:
            found += [
                p
                for p in root.rglob("*.md")
                if ".venv" not in p.parts and not p.name.startswith("._")
            ]
    return sorted(found)


def relative_links(path: Path) -> list[str]:
    """Targets of links that point inside the repository, with any anchor removed."""
    text = FENCE.sub("", path.read_text(encoding="utf-8"))
    targets = []
    for raw in LINK.findall(text):
        target = raw.split()[0] if raw.split() else raw
        if target.startswith(EXTERNAL) or not target:
            continue
        targets.append(target.split("#", 1)[0])
    return [t for t in targets if t]


def test_the_expected_docs_exist() -> None:
    """Four field READMEs plus the top-level one, so the split is actually in place."""
    assert (REPO / "README.md").is_file()
    for domain in ("eecs", "che", "mech", "tex"):
        assert (REPO / "domains" / domain / "README.md").is_file(), domain


@pytest.mark.parametrize("path", markdown_files(), ids=lambda p: str(p.relative_to(REPO)))
def test_relative_links_resolve(path: Path) -> None:
    missing = []
    for target in relative_links(path):
        resolved = (path.parent / target).resolve()
        if not resolved.exists():
            missing.append(target)
    assert missing == [], f"{path.relative_to(REPO)} links to missing: {missing}"


def test_no_markdown_file_is_orphaned() -> None:
    """Every field README must be reachable from the top-level one, or nobody will read it."""
    top = (REPO / "README.md").read_text(encoding="utf-8")
    for domain in ("eecs", "che", "mech", "tex"):
        assert f"domains/{domain}/README.md" in top, f"{domain} README is not linked from the top"


def test_top_level_readme_is_not_eecs_only() -> None:
    """The landing page names every pack, so it does not read as a single-field document."""
    top = (REPO / "README.md").read_text(encoding="utf-8")
    for domain in ("eecs", "che", "mech", "tex"):
        assert f"`{domain}`" in top, f"the top-level README never mentions {domain}"
