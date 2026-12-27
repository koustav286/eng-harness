"""The benchmark's arithmetic is what a cost or a latency claim rests on.

These tests cover the parts that can be silently wrong: percentile interpolation, price
lookup that must not invent a rate, aggregation, and the projection. Rendering is checked
for shape only.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import REPO

from eng_harness.bench import (
    Case,
    CompileSample,
    LiveRow,
    LiveSummary,
    Price,
    PriceTable,
    compile_rows,
    load_cases,
    percentile,
    project_cost,
    render_compile,
    render_live,
)
from eng_harness.core.budget import Usage
from eng_harness.errors import ConfigError

CORPUS = REPO / "benchmarks/sectors.yaml"


def sample(
    sector: str, skill: str, tokens: int, micros: float, domain: str = "eecs"
) -> CompileSample:
    return CompileSample(Case(domain, sector, "prompt", (skill,)), tokens, micros)


def test_load_cases_reads_the_shipped_corpus() -> None:
    cases = load_cases(CORPUS)
    assert cases
    assert all(c.domain and c.prompt and c.skills for c in cases)
    assert len({c.area for c in cases}) >= 10


@pytest.mark.parametrize(
    "body",
    [
        "version: 1\ncases: [{domain: d, sector: a, prompt: p, skills: [s]}]\n",
        "version: 2\ncases: []\n",
        "version: 2\ncases: [{sector: a, prompt: p, skills: [s]}]\n",
        "version: 2\ncases: [{domain: d, sector: a, prompt: p}]\n",
        "version: 2\ncases: [{domain: d, sector: a, prompt: p, skills: []}]\n",
        "cases: [{domain: d, sector: a, prompt: p, skills: [s]}]\n",
        "not-a-mapping\n",
    ],
)
def test_load_cases_rejects_a_malformed_corpus(tmp_path: Path, body: str) -> None:
    path = tmp_path / "sectors.yaml"
    path.write_text(body, encoding="utf-8")
    with pytest.raises(ConfigError):
        load_cases(path)


def test_load_cases_reports_a_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ConfigError, match="sectors.yaml"):
        load_cases(tmp_path / "sectors.yaml")


@pytest.mark.parametrize(
    ("values", "q", "expected"),
    [
        ([], 0.5, 0.0),
        ([4.0], 0.5, 4.0),
        ([1.0, 2.0, 3.0], 0.5, 2.0),
        ([1.0, 2.0, 3.0], 0.0, 1.0),
        ([1.0, 2.0, 3.0], 1.0, 3.0),
        ([1.0, 2.0, 3.0, 4.0], 0.5, 2.5),
        ([10.0, 1.0, 5.0], 0.5, 5.0),
    ],
)
def test_percentile(values: list[float], q: float, expected: float) -> None:
    assert percentile(values, q) == pytest.approx(expected)


@pytest.mark.parametrize("q", [-0.1, 1.1])
def test_percentile_rejects_a_bad_quantile(q: float) -> None:
    with pytest.raises(ValueError, match="between 0 and 1"):
        percentile([1.0], q)


def test_price_cost_uses_both_directions() -> None:
    price = Price(input_per_mtok=3.0, output_per_mtok=15.0)
    assert price.cost(Usage(1_000_000, 0, 0)) == pytest.approx(3.0)
    assert price.cost(Usage(0, 1_000_000, 0)) == pytest.approx(15.0)
    assert price.cost(Usage(1000, 2000, 0)) == pytest.approx(0.003 + 0.03)


def test_cached_input_is_not_double_counted() -> None:
    """``cached`` is part of ``input``, so pricing must read ``input`` only."""
    price = Price(10.0, 10.0)
    usage = Usage(input=1000, output=0, cached=900)
    assert price.cost(usage) == pytest.approx(0.01)


def test_price_table_reads_a_model(tmp_path: Path) -> None:
    path = tmp_path / "prices.yaml"
    path.write_text("models:\n  m1: {input: 2.0, output: 8.0}\n", encoding="utf-8")
    price = PriceTable.load(path).get("m1")
    assert price == Price(2.0, 8.0)


def test_unpriced_model_stays_unpriced(tmp_path: Path) -> None:
    """No published rate must never become zero dollars."""
    path = tmp_path / "prices.yaml"
    path.write_text("models:\n  m1: {input: 2.0, output: 8.0}\n", encoding="utf-8")
    assert PriceTable.load(path).get("other") is None


def test_with_default_prices_every_model(tmp_path: Path) -> None:
    path = tmp_path / "prices.yaml"
    path.write_text("models:\n  m1: {input: 2.0, output: 8.0}\n", encoding="utf-8")
    table = PriceTable.load(path).with_default(Price(1.0, 4.0))
    assert table.get("m1") == Price(2.0, 8.0)
    assert table.get("anything") == Price(1.0, 4.0)


def test_price_table_accepts_the_shipped_empty_file() -> None:
    table = PriceTable.load(REPO / "benchmarks/prices.yaml")
    assert table.get("some-model") is None


@pytest.mark.parametrize(
    "body",
    [
        "models: [1, 2]\n",
        "models:\n  m1: {input: 1.0}\n",
        "models:\n  m1: {input: x, output: 1.0}\n",
    ],
)
def test_price_table_rejects_a_bad_entry(tmp_path: Path, body: str) -> None:
    path = tmp_path / "prices.yaml"
    path.write_text(body, encoding="utf-8")
    with pytest.raises(ConfigError):
        PriceTable.load(path)


def test_compile_rows_groups_by_sector_and_workflow() -> None:
    samples = [
        sample("power_energy", "circuit_simulation", 100, 10.0),
        sample("power_energy", "circuit_simulation", 300, 30.0),
        sample("power_energy", "power_magnetics", 200, 20.0),
        sample("quantum", "quantum_hardware", 400, 40.0),
    ]
    sectors, workflows = compile_rows(samples)
    by_sector = {s.sector: s for s in sectors}
    assert by_sector["power_energy"].cases == 3
    assert by_sector["power_energy"].workflows == 2
    assert by_sector["power_energy"].tokens_mean == pytest.approx(200.0)
    assert by_sector["power_energy"].tokens_max == 300
    assert by_sector["quantum"].workflows == 1
    by_workflow = {w.skill: w for w in workflows}
    assert by_workflow["circuit_simulation"].cases == 2
    assert by_workflow["circuit_simulation"].tokens_min == 100
    assert by_workflow["circuit_simulation"].compile_us_p50 == pytest.approx(20.0)
    assert [s.area for s in sectors] == ["eecs/power_energy", "eecs/quantum"]


def test_compile_rows_copes_with_nothing() -> None:
    assert compile_rows([]) == ([], [])


def test_project_cost_sums_input_and_assumed_output() -> None:
    samples = [sample("a", "s1", 1000, 1.0), sample("a", "s1", 2000, 1.0)]
    price = Price(3.0, 15.0)
    # case 1: 1000 input + 800 output, case 2: 2000 input + 800 output
    expected = (1000 * 3.0 + 800 * 15.0 + 2000 * 3.0 + 800 * 15.0) / 1_000_000
    assert project_cost(samples, price, 800) == pytest.approx(expected)
    assert project_cost(samples, price, 800) == pytest.approx(0.033)


def test_project_cost_is_unknown_without_a_price() -> None:
    assert project_cost([sample("a", "s1", 1000, 1.0)], None, 800) is None


def test_live_row_throughput() -> None:
    row = LiveRow(
        "d",
        "a",
        "s1",
        "p",
        seconds=2.0,
        usage=Usage(10, 400, 0),
        cost_usd=0.5,
        finish_reason="stop",
    )
    assert row.tokens_per_second == pytest.approx(200.0)


def test_live_row_throughput_survives_a_zero_clock() -> None:
    row = LiveRow("d", "a", "s1", "p", 0.0, Usage(10, 400, 0), 0.5, "stop")
    assert row.tokens_per_second == 0.0


def test_live_summary_cost_is_unknown_when_any_row_is_unpriced() -> None:
    summary = LiveSummary(model="m")
    summary.rows.append(LiveRow("d", "a", "s1", "p", 1.0, Usage(1, 1, 0), 0.25, "stop"))
    assert summary.cost() == pytest.approx(0.25)
    summary.rows.append(LiveRow("d", "a", "s2", "p", 1.0, Usage(1, 1, 0), None, "stop"))
    assert summary.priced is False
    assert summary.cost() is None


def test_live_summary_groups_by_area() -> None:
    summary = LiveSummary(model="m")
    summary.rows += [
        LiveRow("x", "a", "s1", "p", 1.0, Usage(1, 10, 0), 0.1, "stop"),
        LiveRow("x", "a", "s2", "p", 3.0, Usage(1, 10, 0), 0.1, "stop"),
        LiveRow("x", "b", "s3", "p", 2.0, Usage(1, 10, 0), 0.1, "stop"),
    ]
    grouped = summary.by_area()
    assert set(grouped) == {"x/a", "x/b"}
    assert [r.seconds for r in grouped["x/a"]] == [1.0, 3.0]


def test_live_summary_separates_same_sector_id_in_two_domains() -> None:
    """``methods`` means something different in each domain, so it must not merge."""
    summary = LiveSummary(model="m")
    summary.rows += [
        LiveRow("eecs", "methods", "s1", "p", 1.0, Usage(1, 10, 0), 0.1, "stop"),
        LiveRow("che", "methods", "s2", "p", 2.0, Usage(1, 10, 0), 0.1, "stop"),
    ]
    assert set(summary.by_area()) == {"eecs/methods", "che/methods"}


def test_render_compile_emits_one_row_per_sector_and_workflow() -> None:
    samples = [
        sample("power_energy", "circuit_simulation", 100, 10.0),
        sample("quantum", "quantum_hardware", 200, 20.0),
    ]
    sectors, workflows = compile_rows(samples)
    text = render_compile(sectors, workflows)
    assert "| Domain/sector | Workflows | Cases | Mean tokens |" in text
    assert "`eecs/power_energy`" in text
    assert "`eecs/quantum`" in text
    assert "`quantum_hardware`" in text
    assert text.count("\n| `eecs/power_energy` |") == 2  # once per table


def test_render_live_reports_cost_only_when_priced() -> None:
    priced = LiveSummary(model="m")
    priced.rows.append(LiveRow("d", "a", "s1", "p", 2.0, Usage(100, 50, 0), 0.01, "stop"))
    assert "| Cost |" in render_live(priced)

    unpriced = LiveSummary(model="m", errors=["a/s1: boom"])
    unpriced.rows.append(LiveRow("d", "a", "s1", "p", 2.0, Usage(100, 50, 0), None, "stop"))
    text = render_live(unpriced)
    assert "| Cost |" not in text
    assert "no price is published" in text
    assert "a/s1: boom" in text
