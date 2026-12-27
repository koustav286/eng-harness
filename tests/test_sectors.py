"""The sector corpus must stay consistent with the manifests and the router.

``benchmarks/sectors.yaml`` is the shared ground truth for two consumers: these tests,
which prove the router selects the documented workflow, and ``scripts/bench_sectors.py``,
which measures how long a sector actually takes. Keeping the corpus honest here means a
benchmark number can never be explained away as a routing accident.
"""

from __future__ import annotations

from collections import defaultdict

import pytest
import yaml
from conftest import REPO

from eng_harness.core.budget import TokenBudgeter
from eng_harness.core.compiler import PromptCompiler
from eng_harness.core.router import Router
from eng_harness.core.tokens import TokenCounter
from eng_harness.registry import Registry

SECTORS = yaml.safe_load((REPO / "benchmarks/sectors.yaml").read_text(encoding="utf-8"))
CASES: list[dict[str, object]] = SECTORS["cases"]


@pytest.fixture(scope="module")
def router() -> Router:
    return Router(Registry([REPO / "domains"]))


@pytest.mark.parametrize("case", CASES, ids=lambda c: str(c["prompt"])[:40])
def test_sector_case_routes_to_its_workflow(router: Router, case: dict[str, object]) -> None:
    selection = router.route(str(case["prompt"]))
    assert list(selection.domains) == ["eecs"]
    assert [s.name for s in selection.skills] == case["skills"]


@pytest.mark.parametrize("case", CASES, ids=lambda c: str(c["prompt"])[:40])
def test_sector_matches_the_workflows_own_sector(router: Router, case: dict[str, object]) -> None:
    """A case labelled with one sector must exercise a workflow from that sector."""
    registry = Registry([REPO / "domains"])
    manifest = registry.get("eecs").manifest
    first = str(case["skills"][0])  # type: ignore[index]
    spec = manifest.skill(first)
    assert spec is not None, f"{first} is not an EECS skill"
    assert spec.sector == case["sector"], (
        f"{first} belongs to sector {spec.sector!r}, case says {case['sector']!r}"
    )


def test_every_eecs_workflow_has_a_sector(router: Router) -> None:
    """An untagged workflow cannot be measured per sector, so refuse to ship one."""
    manifest = Registry([REPO / "domains"]).get("eecs").manifest
    missing = [s.name for s in manifest.skills if not s.sector]
    assert missing == [], f"skills without a sector: {missing}"


def test_every_eecs_workflow_is_benched(router: Router) -> None:
    """A workflow no case selects is unmeasured; the corpus must cover all of them."""
    manifest = Registry([REPO / "domains"]).get("eecs").manifest
    covered = {str(c["skills"][0]) for c in CASES}  # type: ignore[index]
    unbenched = sorted({s.name for s in manifest.skills} - covered)
    assert unbenched == [], f"no sector case selects: {unbenched}"


def test_corpus_sector_ids_exist_in_the_manifest(router: Router) -> None:
    manifest = Registry([REPO / "domains"]).get("eecs").manifest
    known = {s.sector for s in manifest.skills}
    unknown = sorted({str(c["sector"]) for c in CASES} - known)
    assert unknown == [], f"corpus uses unknown sectors: {unknown}"


def test_every_sector_is_exercised(router: Router) -> None:
    """A sector with no case would report a blank row in the benchmark."""
    manifest = Registry([REPO / "domains"]).get("eecs").manifest
    declared = {s.sector for s in manifest.skills}
    seen = defaultdict(int)
    for case in CASES:
        seen[str(case["sector"])] += 1
    assert set(seen) == declared, f"sectors without cases: {sorted(declared - set(seen))}"


def test_corpus_prompts_are_unique() -> None:
    prompts = [str(c["prompt"]) for c in CASES]
    duplicates = {p for p in prompts if prompts.count(p) > 1}
    assert duplicates == set(), f"duplicate prompts: {duplicates}"


def test_corpus_version_is_declared() -> None:
    assert SECTORS["version"] == 1


#: A sector answer may buy at most this much context. The corpus measures 550-653
#: tokens today, so this is a regression guard, not a tight fit: it catches a skill that
#: grows past a cap or a schema that gets attached to too many workflows.
ROUTED_PROMPT_CEILING = 800


def test_routed_prompt_stays_under_the_ceiling() -> None:
    """Breadth is only cheap while the routed prompt stays small."""
    counter = TokenCounter()
    if not counter.exact:
        pytest.skip("the ceiling is a token count, so it needs the tiktoken encoding")
    registry = Registry([REPO / "domains"])
    router = Router(registry)
    compiler = PromptCompiler(registry, counter, TokenBudgeter("fail"), max_tokens=10**6)
    for case in CASES:
        prompt = str(case["prompt"])
        compiled = compiler.compile(router.route(prompt))
        assert compiled.tokens <= ROUTED_PROMPT_CEILING, (
            f"{prompt!r} routes to {compiled.tokens} tokens, over {ROUTED_PROMPT_CEILING}"
        )
