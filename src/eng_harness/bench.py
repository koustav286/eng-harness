"""Measure what each sector workflow costs and how fast it answers.

Two questions, two costs. Compiling a prompt is free and takes microseconds, so the
offline half of this module answers "how much context does this workflow buy me, and
what would a full run cost" without a provider. Calling a provider is neither free nor
fast, so the live half answers "how many seconds and dollars does this sector actually
take" and refuses to guess: a model with no published price is reported as unpriced
rather than with an invented number.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from eng_harness.core.budget import Usage
from eng_harness.errors import ConfigError

MILLION = 1_000_000.0
#: ``benchmarks/sectors.yaml`` format. Version 2 added the required ``domain``.
CORPUS_VERSION = 2


@dataclass(frozen=True)
class Case:
    """One labelled prompt in ``benchmarks/sectors.yaml``.

    ``domain`` is the domain pack the router must select, and ``sector`` is a practice
    area inside it. Sector ids are unique per domain, not globally, so every grouping
    keys on the pair.
    """

    domain: str
    sector: str
    prompt: str
    skills: tuple[str, ...]

    @property
    def area(self) -> str:
        """``domain/sector``, the label used in every table."""
        return f"{self.domain}/{self.sector}"


@dataclass(frozen=True)
class Price:
    """Published dollars per million tokens."""

    input_per_mtok: float
    output_per_mtok: float

    def cost(self, usage: Usage) -> float:
        return (usage.input * self.input_per_mtok + usage.output * self.output_per_mtok) / MILLION


class PriceTable:
    """``benchmarks/prices.yaml``: a model absent from it is unpriced, never free."""

    def __init__(self, prices: dict[str, Price]) -> None:
        self._prices = prices

    @classmethod
    def load(cls, path: Path) -> PriceTable:
        try:
            raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        except OSError as exc:
            raise ConfigError(f"{path}: {exc.strerror}") from exc
        except yaml.YAMLError as exc:
            raise ConfigError(f"{path}: invalid YAML: {exc}") from exc
        models = raw.get("models") or {}
        if not isinstance(models, dict):
            raise ConfigError(f"{path}: 'models' must be a mapping of model id to prices")
        prices: dict[str, Price] = {}
        for model, entry in models.items():
            if not isinstance(entry, dict) or "input" not in entry or "output" not in entry:
                raise ConfigError(f"{path}: {model} needs 'input' and 'output' per Mtok")
            try:
                prices[str(model)] = Price(float(entry["input"]), float(entry["output"]))
            except (TypeError, ValueError) as exc:
                raise ConfigError(f"{path}: {model} has a non-numeric price") from exc
        return cls(prices)

    def get(self, model: str) -> Price | None:
        return self._prices.get(model)

    def with_default(self, price: Price) -> PriceTable:
        """Return a table that also answers for any model not listed."""
        return _DefaultPriceTable(self._prices, price)


class _DefaultPriceTable(PriceTable):
    """Applies one price to every model, for ``--price-in/--price-out``."""

    def __init__(self, prices: dict[str, Price], default: Price) -> None:
        super().__init__(prices)
        self._default = default

    def get(self, model: str) -> Price | None:
        return super().get(model) or self._default


def load_cases(path: Path) -> tuple[Case, ...]:
    """Read and check the sector corpus."""
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise ConfigError(f"{path}: {exc.strerror}") from exc
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path}: invalid YAML: {exc}") from exc
    if not isinstance(raw, dict) or raw.get("version") != CORPUS_VERSION:
        raise ConfigError(f"{path}: expected 'version: {CORPUS_VERSION}'")
    entries = raw.get("cases")
    if not isinstance(entries, list) or not entries:
        raise ConfigError(f"{path}: no cases")
    cases: list[Case] = []
    for index, entry in enumerate(entries, start=1):
        if not isinstance(entry, dict):
            raise ConfigError(f"{path}: case {index} is not a mapping")
        try:
            domain = str(entry["domain"])
            sector = str(entry["sector"])
            prompt = str(entry["prompt"])
            skills = tuple(str(s) for s in entry["skills"])
        except KeyError as exc:
            raise ConfigError(f"{path}: case {index} is missing {exc.args[0]}") from exc
        if not prompt.strip() or not skills:
            raise ConfigError(f"{path}: case {index} needs a prompt and at least one skill")
        cases.append(Case(domain, sector, prompt, skills))
    return tuple(cases)


def percentile(values: Sequence[float], q: float) -> float:
    """Linear-interpolated percentile, so ``q=0.5`` is the median. Empty is zero."""
    if not values:
        return 0.0
    if not 0.0 <= q <= 1.0:
        raise ValueError("q must be between 0 and 1")
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = q * (len(ordered) - 1)
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


@dataclass(frozen=True)
class CompileSample:
    """One routed prompt, measured without a provider."""

    case: Case
    tokens: int
    micros: float


@dataclass
class WorkflowRow:
    domain: str
    sector: str
    skill: str
    cases: int
    tokens_mean: float
    tokens_min: int
    tokens_max: int
    compile_us_p50: float
    compile_us_p95: float

    @property
    def area(self) -> str:
        return f"{self.domain}/{self.sector}"


@dataclass
class SectorRow:
    domain: str
    sector: str
    workflows: int
    cases: int
    tokens_mean: float
    tokens_max: int
    compile_us_p50: float
    compile_us_p95: float

    @property
    def area(self) -> str:
        return f"{self.domain}/{self.sector}"


@dataclass
class LiveRow:
    """One real provider call: latency, tokens, and the cost when it is priced."""

    domain: str
    sector: str
    skill: str
    prompt: str
    seconds: float
    usage: Usage
    cost_usd: float | None
    finish_reason: str

    @property
    def tokens_per_second(self) -> float:
        return self.usage.output / self.seconds if self.seconds > 0 else 0.0


@dataclass
class LiveSummary:
    model: str
    rows: list[LiveRow] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def by_area(self) -> dict[str, list[LiveRow]]:
        """Group by ``domain/sector``; sector ids are only unique within a domain."""
        grouped: dict[str, list[LiveRow]] = {}
        for row in self.rows:
            grouped.setdefault(f"{row.domain}/{row.sector}", []).append(row)
        return grouped

    @property
    def priced(self) -> bool:
        """True only when every row is priced, so a total is never partially counted."""
        return bool(self.rows) and all(row.cost_usd is not None for row in self.rows)

    def cost(self) -> float | None:
        if not self.priced:
            return None
        return sum(row.cost_usd or 0.0 for row in self.rows)


def compile_rows(samples: Sequence[CompileSample]) -> tuple[list[SectorRow], list[WorkflowRow]]:
    """Aggregate compile samples into sector and workflow tables."""
    per_workflow: dict[tuple[str, str, str], list[CompileSample]] = {}
    per_sector: dict[tuple[str, str], list[CompileSample]] = {}
    for sample in samples:
        case = sample.case
        per_workflow.setdefault((case.domain, case.sector, case.skills[0]), []).append(sample)
        per_sector.setdefault((case.domain, case.sector), []).append(sample)

    workflows = [
        WorkflowRow(
            domain=domain,
            sector=sector,
            skill=skill,
            cases=len(group),
            tokens_mean=_mean(s.tokens for s in group),
            tokens_min=min(s.tokens for s in group),
            tokens_max=max(s.tokens for s in group),
            compile_us_p50=percentile([s.micros for s in group], 0.5),
            compile_us_p95=percentile([s.micros for s in group], 0.95),
        )
        for (domain, sector, skill), group in sorted(per_workflow.items())
    ]
    sectors = [
        SectorRow(
            domain=domain,
            sector=sector,
            workflows=len({s.case.skills[0] for s in group}),
            cases=len(group),
            tokens_mean=_mean(s.tokens for s in group),
            tokens_max=max(s.tokens for s in group),
            compile_us_p50=percentile([s.micros for s in group], 0.5),
            compile_us_p95=percentile([s.micros for s in group], 0.95),
        )
        for (domain, sector), group in sorted(per_sector.items())
    ]
    return sectors, workflows


def project_cost(
    samples: Sequence[CompileSample], price: Price | None, output_tokens: int
) -> float | None:
    """What this corpus would cost to answer once, or None when it is unpriced."""
    if price is None:
        return None
    return sum(price.cost(Usage(sample.tokens, output_tokens, 0)) for sample in samples)


def _mean(values: Iterable[float]) -> float:
    numbers = [float(v) for v in values]
    return sum(numbers) / len(numbers) if numbers else 0.0


def render_compile(sectors: Sequence[SectorRow], workflows: Sequence[WorkflowRow]) -> str:
    """Markdown for the offline half: context cost and harness latency per sector."""
    lines = [
        "## Cost of context, per sector",
        "",
        "| Domain/sector | Workflows | Cases | Mean tokens | Max tokens "
        "| Compile p50 | Compile p95 |",
        "|---|---|---|---|---|---|---|",
    ]
    lines += [
        f"| `{s.domain}/{s.sector}` | {s.workflows} | {s.cases} | {s.tokens_mean:.0f} "
        f"| {s.tokens_max} | {s.compile_us_p50:.0f} us | {s.compile_us_p95:.0f} us |"
        for s in sectors
    ]
    lines += [
        "",
        "## Every workflow",
        "",
        "| Domain/sector | Workflow | Cases | Tokens | Compile p50 |",
        "|---|---|---|---|---|",
    ]
    lines += [
        f"| `{w.domain}/{w.sector}` | `{w.skill}` | {w.cases} | {w.tokens_mean:.0f} "
        f"| {w.compile_us_p50:.0f} us |"
        for w in workflows
    ]
    return "\n".join(lines) + "\n"


def render_live(summary: LiveSummary) -> str:
    """Markdown for the live half: latency, throughput, and cost per sector."""
    priced = summary.priced
    header = [
        "Domain/sector",
        "Cases",
        "Latency mean",
        "p50",
        "p95",
        "Max",
        "Out tokens",
        "tok/s",
    ]
    if priced:
        header.append("Cost")
    lines = [
        f"## Live answers on `{summary.model}`",
        "",
        "| " + " | ".join(header) + " |",
        "|" + "---|" * len(header),
    ]
    for area, rows in sorted(summary.by_area().items()):
        seconds = [r.seconds for r in rows]
        cells = [
            f"`{area}`",
            str(len(rows)),
            f"{_mean(seconds):.2f} s",
            f"{percentile(seconds, 0.5):.2f} s",
            f"{percentile(seconds, 0.95):.2f} s",
            f"{max(seconds):.2f} s",
            str(sum(r.usage.output for r in rows)),
            f"{_mean([r.tokens_per_second for r in rows]):.1f}",
        ]
        if priced:
            cost = sum(r.cost_usd or 0.0 for r in rows)
            cells.append(f"${cost:.4f}" if all(r.cost_usd is not None for r in rows) else "-")
        lines.append("| " + " | ".join(cells) + " |")
    total = summary.cost()
    if total is not None:
        slowest = max(summary.rows, key=lambda r: r.seconds)
        lines += [
            "",
            f"Total: ${total:.4f} across {len(summary.rows)} calls. "
            f"Slowest single answer: {slowest.seconds:.2f} s (`{slowest.skill}`).",
        ]
    else:
        lines += [
            "",
            "Cost is unavailable: no price is published for this model in "
            "`benchmarks/prices.yaml`. Tokens above are the provider's own counts.",
        ]
    if summary.errors:
        lines += ["", "Failures:", ""]
        lines += [f"- {error}" for error in summary.errors]
    return "\n".join(lines) + "\n"
