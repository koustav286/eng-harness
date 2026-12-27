"""The sector corpus must stay consistent with the manifests and the router.

``benchmarks/sectors.yaml`` is the shared ground truth for two consumers: these tests,
which prove the router selects the documented workflow, and ``scripts/bench_sectors.py``,
which measures how long a sector actually takes. Keeping the corpus honest here means a
benchmark number can never be explained away as a routing accident.

A case names its ``domain`` explicitly because sector ids are only unique within a
domain: ``methods`` exists in both ``eecs`` and ``che``.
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
DOMAINS = sorted({str(c["domain"]) for c in CASES})

#: A sector answer may buy at most this much context, per domain. Declared per domain
#: rather than globally so that adding one is a deliberate statement about its budget.
#: The eecs corpus measures 550-653 tokens, so this is a regression guard, not a fit.
ROUTED_PROMPT_CEILING = {"eecs": 800, "che": 800}


def ids(case: dict[str, object]) -> str:
    return f"{case['domain']}/{case['sector']}:{str(case['prompt'])[:34]}"


@pytest.fixture(scope="module")
def router() -> Router:
    return Router(Registry([REPO / "domains"]))


@pytest.fixture(scope="module")
def registry() -> Registry:
    return Registry([REPO / "domains"])


def cases_for(domain: str) -> list[dict[str, object]]:
    return [c for c in CASES if c["domain"] == domain]


@pytest.mark.parametrize("case", CASES, ids=ids)
def test_sector_case_routes_to_its_workflow(router: Router, case: dict[str, object]) -> None:
    selection = router.route(str(case["prompt"]))
    assert list(selection.domains) == [case["domain"]]
    assert [s.name for s in selection.skills] == case["skills"]


@pytest.mark.parametrize("case", CASES, ids=ids)
def test_sector_matches_the_workflows_own_sector(
    registry: Registry, case: dict[str, object]
) -> None:
    """A case labelled with one sector must exercise a workflow from that sector."""
    manifest = registry.get(str(case["domain"])).manifest
    first = str(case["skills"][0])  # type: ignore[index]
    spec = manifest.skill(first)
    assert spec is not None, f"{first} is not a {case['domain']} skill"
    assert spec.sector == case["sector"], (
        f"{first} belongs to sector {spec.sector!r}, case says {case['sector']!r}"
    )


@pytest.mark.parametrize("domain", DOMAINS)
def test_every_covered_workflow_has_a_sector(registry: Registry, domain: str) -> None:
    """An untagged workflow cannot be measured per sector, so refuse to ship one."""
    manifest = registry.get(domain).manifest
    missing = [s.name for s in manifest.skills if not s.sector]
    assert missing == [], f"{domain} skills without a sector: {missing}"


@pytest.mark.parametrize("domain", DOMAINS)
def test_every_covered_workflow_is_benched(domain: str) -> None:
    """A workflow no case selects is unmeasured; the corpus must cover all of them."""
    manifest = Registry([REPO / "domains"]).get(domain).manifest
    covered = {str(c["skills"][0]) for c in cases_for(domain)}  # type: ignore[index]
    unbenched = sorted({s.name for s in manifest.skills} - covered)
    assert unbenched == [], f"no {domain} sector case selects: {unbenched}"


@pytest.mark.parametrize("domain", DOMAINS)
def test_corpus_sector_ids_exist_in_the_manifest(registry: Registry, domain: str) -> None:
    known = {s.sector for s in registry.get(domain).manifest.skills}
    unknown = sorted({str(c["sector"]) for c in cases_for(domain)} - known)
    assert unknown == [], f"{domain} corpus uses unknown sectors: {unknown}"


@pytest.mark.parametrize("domain", DOMAINS)
def test_every_sector_is_exercised(registry: Registry, domain: str) -> None:
    """A sector with no case would report a blank row in the benchmark."""
    declared = {s.sector for s in registry.get(domain).manifest.skills}
    seen = defaultdict(int)
    for case in cases_for(domain):
        seen[str(case["sector"])] += 1
    assert set(seen) == declared, f"{domain} sectors without cases: {sorted(declared - set(seen))}"


def test_corpus_prompts_are_unique() -> None:
    prompts = [str(c["prompt"]) for c in CASES]
    duplicates = {p for p in prompts if prompts.count(p) > 1}
    assert duplicates == set(), f"duplicate prompts: {duplicates}"


def test_corpus_version_is_declared() -> None:
    assert SECTORS["version"] == 2


def test_every_corpus_domain_is_installed(registry: Registry) -> None:
    installed = {d.manifest.id for d in registry}
    assert sorted(set(DOMAINS) - installed) == []


@pytest.mark.parametrize("domain", DOMAINS)
def test_routed_prompt_stays_under_the_ceiling(registry: Registry, domain: str) -> None:
    """Breadth is only cheap while the routed prompt stays small."""
    assert domain in ROUTED_PROMPT_CEILING, (
        f"{domain} has sector cases but no declared prompt ceiling"
    )
    counter = TokenCounter()
    if not counter.exact:
        pytest.skip("the ceiling is a token count, so it needs the tiktoken encoding")
    compiler = PromptCompiler(registry, counter, TokenBudgeter("fail"), max_tokens=10**6)
    router = Router(registry)
    ceiling = ROUTED_PROMPT_CEILING[domain]
    for case in cases_for(domain):
        prompt = str(case["prompt"])
        compiled = compiler.compile(router.route(prompt))
        assert compiled.tokens <= ceiling, (
            f"{domain}: {prompt!r} routes to {compiled.tokens} tokens, over {ceiling}"
        )
