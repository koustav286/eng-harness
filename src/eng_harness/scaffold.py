"""Boilerplate for ``eng-harness add-domain``. The result validates as generated."""

from __future__ import annotations

import re
from pathlib import Path

from eng_harness.errors import DomainError

_FILES = {
    "manifest.yaml": """\
id: {id}
name: {title}
description: One line on what this field covers.
triggers:            # subject keywords; must not repeat another domain's
  - {phrase}
token_budget: 1000   # cap for primitives + skills + schemas in one prompt
dependencies: []     # ids of domains whose primitives this one builds on
skills:
  - name: literature_synthesis
    description: Compare sources and state what they support.
    triggers: [literature, review, survey, compare, state of the art]
    output_schema: comparison_matrix.md
""",
    "primitives.md": """\
<!-- Comments are stripped before use. Keep this file under 300 tokens and include only what
a model gets wrong or leaves ambiguous: units, sign conventions, notation, validity limits. -->
- Units: SI; convert inputs first and state the original unit.
- Notation: define each symbol at first use; state sign conventions.
- Report validity range and uncertainty with every correlation or property value.
""",
    "skills/literature_synthesis.md": """\
<!-- One workflow per file, written as steps. -->
1. Fix scope: question, conditions, inclusion criteria.
2. Extract per source: method, conditions, result with units and uncertainty, limits.
3. Normalize units and definitions before comparing; flag results that are not comparable.
4. Separate agreement, conflict (with likely cause), and gaps.
5. Cite only supplied or verifiable sources; mark the rest "unverified".
""",
    "schemas/comparison_matrix.md": """\
| Source | Method | Conditions | Result (units) | Limits |
|---|---|---|---|---|

Then: Consensus / Conflicts / Gaps, one line each.
""",
    "README.md": """\
# {title} (`{id}`)

One line on what this field covers. **N workflows.**

Each workflow is a terse numbered checklist compiled into model instructions: what to record, what
to do, which independent oracle proves the result without trusting the tool, and what evidence to
retain.

## Workflows

| Workflow | What it does | Output |
|---|---|---|
| `literature_synthesis` | Compare sources and state what they support | `comparison_matrix.md` |

Tag each workflow with a `sector` once the field is broad enough to have practice areas. The sector
is documentation and measurement metadata; it never affects routing.

## The oracle

Say here what an independent check means in this field, and put the specific oracle next to each
workflow. A tool's own report is a claim, not evidence.

| Workflow | Oracle |
|---|---|
| `literature_synthesis` | every claim traceable to a supplied or verifiable source |

## Budget

`primitives.md` is capped at 299 tokens and the domain budget is 900 for primitives plus two skills
plus their schemas. A single skills file is capped at 350 tokens.

Back to the [main README](../../README.md) for install, routing, and how to add a workflow.
""",
}


def add_domain(name: str, root: Path) -> Path:
    """Create ``root/name``. Never overwrites an existing folder."""
    if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
        raise DomainError(f"'{name}': use lowercase letters, digits, and underscores")
    folder = root / name
    if folder.exists():
        raise DomainError(f"{folder} already exists")
    phrase = name.replace("_", " ")
    for relative, template in _FILES.items():
        path = folder / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        text = template.format(id=name, title=phrase.title(), phrase=phrase)
        path.write_text(text, encoding="utf-8", newline="\n")
    return folder
