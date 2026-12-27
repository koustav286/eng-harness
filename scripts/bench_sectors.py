#!/usr/bin/env python3
"""Benchmark EECS sector workflows: context cost, harness latency, and live answers.

Default is free and offline: route and compile every case in ``benchmarks/sectors.yaml``,
then report the prompt tokens each sector buys and how long compiling takes.

``--live`` also sends each case to the configured provider with the disk cache off, so the
numbers are real answers rather than cache hits. That spends money, so the run prints its
projected cost first and refuses to start when the price is unknown or over ``--max-usd``
unless ``--yes`` is passed.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from eng_harness.bench import (
    Case,
    CompileSample,
    LiveRow,
    LiveSummary,
    Price,
    PriceTable,
    compile_rows,
    load_cases,
    project_cost,
    render_compile,
    render_live,
)
from eng_harness.config import load_config
from eng_harness.engine import Engine
from eng_harness.errors import HarnessError
from eng_harness.registry import Registry

REPO = Path(__file__).resolve().parents[1]


def _parse(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--domain", action="append", default=[], metavar="ID", help="Only measure this domain."
    )
    parser.add_argument(
        "--sector",
        action="append",
        default=[],
        metavar="ID",
        help="Only measure this sector. Prefix with the domain when the id is ambiguous.",
    )
    parser.add_argument(
        "--limit", type=int, default=0, metavar="N", help="Stop after N cases, in corpus order."
    )
    parser.add_argument(
        "--repeat",
        type=int,
        default=1,
        metavar="N",
        help="Live only: run every case N times for a latency distribution.",
    )
    parser.add_argument(
        "--warmup",
        type=int,
        default=1,
        metavar="N",
        help="Compile every case N times before measuring, so first-call cost stays out of the "
        "distribution. Default 1; use 0 for cold-start numbers.",
    )
    parser.add_argument("--live", action="store_true", help="Call the provider: costs money.")
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Run --live even when the projection is unknown or over budget.",
    )
    parser.add_argument(
        "--max-usd",
        type=float,
        default=10.0,
        metavar="USD",
        help="Refuse --live above this projected cost unless --yes. Default 10.",
    )
    parser.add_argument(
        "--price-in",
        type=float,
        metavar="USD_PER_MTOK",
        help="Price per million input tokens; overrides benchmarks/prices.yaml.",
    )
    parser.add_argument(
        "--price-out",
        type=float,
        metavar="USD_PER_MTOK",
        help="Price per million output tokens; overrides benchmarks/prices.yaml.",
    )
    parser.add_argument(
        "--output-tokens",
        type=int,
        default=800,
        metavar="N",
        help="Assumed output length for the projection. Default 800.",
    )
    parser.add_argument("--provider", help="Provider profile; defaults to config.yaml.")
    parser.add_argument("--model", help="Model id for the provider profile.")
    parser.add_argument("--config", type=Path, help="Path to config.yaml.")
    parser.add_argument("--json", type=Path, metavar="PATH", help="Also write raw results as JSON.")
    return parser.parse_args(argv)


def _price_table(args: argparse.Namespace) -> PriceTable:
    table = PriceTable.load(REPO / "benchmarks/prices.yaml")
    if (args.price_in is None) != (args.price_out is None):
        raise SystemExit("--price-in and --price-out must be given together")
    if args.price_in is None:
        return table
    assert args.price_out is not None
    return table.with_default(Price(args.price_in, args.price_out))


def main(argv: list[str] | None = None) -> int:
    args = _parse(argv)
    cases = load_cases(REPO / "benchmarks/sectors.yaml")
    if args.sector:
        known = sorted({c.sector for c in cases})
        unknown = sorted(set(args.sector) - set(known))
        if unknown:
            raise SystemExit(f"unknown sector(s): {', '.join(unknown)} (have: {', '.join(known)})")
        cases = tuple(c for c in cases if c.sector in set(args.sector))
    if args.limit:
        cases = cases[: args.limit]
    if not cases:
        raise SystemExit("no cases selected")

    config = load_config(args.config)
    config.cache.enabled = False
    provider = args.provider or config.provider
    if provider not in config.provider_names():
        raise SystemExit(f"unknown provider '{provider}'")
    model = args.model or config.provider_config(provider).model or "unset"
    engine = Engine(config, Registry.discover(config.domain_dirs), args.provider, args.model)

    _verify_routing(engine, cases)
    for _ in range(max(args.warmup, 0)):
        for case in cases:
            engine.compile(case.prompt)

    samples, routed_wrong = _compile(engine, cases)
    if routed_wrong:
        print(
            "error: the corpus routes to a different workflow than it labels. "
            "Run tests/test_sectors.py.\n",
            file=sys.stderr,
        )
        for case, got in routed_wrong:
            print(
                f"  {case.area}: expected {list(case.skills)}, got {got}\n    {case.prompt}",
                file=sys.stderr,
            )
        return 1

    sectors, workflows = compile_rows(samples)
    exact = "exact" if engine.counter.exact else "ESTIMATED"
    domains = len({c.domain for c in cases})
    print("# Sector workflow benchmark\n")
    print(
        f"{len(cases)} cases over {len(sectors)} sectors in {domains} domain(s), "
        f"tokenizer {exact}.\n"
    )
    print(render_compile(sectors, workflows))

    price = _price_table(args).get(model)
    runs = max(args.repeat, 1)
    projected = project_cost(samples, price, args.output_tokens)
    total = None if projected is None else projected * runs
    print(render_projection(model, price, args.output_tokens, len(cases), runs, total))
    print()

    summary = LiveSummary(model=model)
    if args.live:
        if not _confirm(args, total):
            return 1
        summary = _run_live(engine, cases, runs, price, model)
        print(render_live(summary))
    else:
        print(
            "Nothing was called. Compile time above is harness overhead, not model latency. "
            "Re-run with `--live` to measure real answers."
        )

    if args.json:
        args.json.write_text(
            json.dumps(_as_json(samples, summary), indent=2) + "\n", encoding="utf-8"
        )
        print(f"\nwrote {args.json}", file=sys.stderr)
    return 1 if summary.errors else 0


def render_projection(
    model: str,
    price: Price | None,
    output_tokens: int,
    cases: int,
    runs: int,
    total: float | None,
) -> str:
    """The spend preview: no live call may happen without one of these."""
    lines = ["## Projected cost of a live pass", ""]
    if price is None or total is None:
        lines.append(
            f"No published price for `{model}` in `benchmarks/prices.yaml`, so no dollar figure "
            f"is given. Pass `--price-in` and `--price-out`, or add the rate, to price this run."
        )
        return "\n".join(lines)
    per_case = total / cases
    lines += [
        f"`{model}` at ${price.input_per_mtok}/Mtok in and ${price.output_per_mtok}/Mtok out, "
        f"assuming {output_tokens} output tokens per answer, {runs} run(s) per case.",
        "",
        f"- {cases * runs} calls: ${total:.2f}",
        f"- mean per answer: ${per_case:.4f}",
    ]
    return "\n".join(lines)


def _confirm(args: argparse.Namespace, total: float | None) -> bool:
    """A live run must be a decision, not an accident."""
    if args.yes:
        return True
    if total is None:
        print(
            "refusing to run --live: this model has no published price, so the cost is unknown. "
            "Add it to benchmarks/prices.yaml, pass --price-in/--price-out, or pass --yes.",
            file=sys.stderr,
        )
        return False
    if total > args.max_usd:
        print(
            f"refusing to run --live: projected ${total:.2f} exceeds --max-usd "
            f"${args.max_usd:.2f}. Raise --max-usd or pass --yes.",
            file=sys.stderr,
        )
        return False
    return True


def _verify_routing(engine: Engine, cases: tuple[Case, ...]) -> None:
    """Fail before measuring anything if the corpus labels a prompt wrongly."""
    wrong = []
    for case in cases:
        compiled, _ = engine.compile(case.prompt)
        got = [s.name for s in compiled.selection.skills]
        if got != list(case.skills):
            wrong.append((case, got))
    if wrong:
        print(
            "error: the corpus routes to a different workflow than it labels. "
            "Run tests/test_sectors.py.\n",
            file=sys.stderr,
        )
        for case, got in wrong:
            print(
                f"  {case.area}: expected {list(case.skills)}, got {got}\n    {case.prompt}",
                file=sys.stderr,
            )
        raise SystemExit(1)


def _compile(
    engine: Engine, cases: tuple[Case, ...]
) -> tuple[list[CompileSample], list[tuple[Case, list[str]]]]:
    samples: list[CompileSample] = []
    wrong: list[tuple[Case, list[str]]] = []
    for case in cases:
        started = time.perf_counter()
        compiled, _ = engine.compile(case.prompt)
        micros = (time.perf_counter() - started) * 1e6
        got = [s.name for s in compiled.selection.skills]
        if got != list(case.skills):
            wrong.append((case, got))
            continue
        samples.append(CompileSample(case=case, tokens=compiled.tokens, micros=micros))
    return samples, wrong


def _run_live(
    engine: Engine, cases: tuple[Case, ...], runs: int, price: Price | None, model: str
) -> LiveSummary:
    summary = LiveSummary(model=model)
    for case in cases:
        for _ in range(runs):
            started = time.perf_counter()
            try:
                result = engine.run(case.prompt)
            except HarnessError as exc:
                summary.errors.append(f"{case.area}/{case.skills[0]}: {exc}")
                continue
            seconds = time.perf_counter() - started
            usage = result.response.usage
            summary.rows.append(
                LiveRow(
                    domain=case.domain,
                    sector=case.sector,
                    skill=case.skills[0],
                    prompt=case.prompt,
                    seconds=seconds,
                    usage=usage,
                    cost_usd=price.cost(usage) if price else None,
                    finish_reason=result.response.finish_reason,
                )
            )
            print(
                f"  {case.sector}/{case.skills[0]} {seconds:.2f}s {usage.input}+{usage.output} tok",
                file=sys.stderr,
            )
    return summary


def _as_json(samples: list[CompileSample], summary: LiveSummary) -> dict[str, object]:
    return {
        "cases": [
            {
                "domain": s.case.domain,
                "sector": s.case.sector,
                "skills": list(s.case.skills),
                "prompt": s.case.prompt,
                "tokens": s.tokens,
                "compile_us": round(s.micros, 1),
            }
            for s in samples
        ],
        "live": [
            {
                "domain": row.domain,
                "sector": row.sector,
                "skill": row.skill,
                "prompt": row.prompt,
                "seconds": round(row.seconds, 4),
                "input_tokens": row.usage.input,
                "output_tokens": row.usage.output,
                "cost_usd": None if row.cost_usd is None else round(row.cost_usd, 6),
                "finish_reason": row.finish_reason,
            }
            for row in summary.rows
        ],
        "errors": summary.errors,
    }


if __name__ == "__main__":
    raise SystemExit(main())
