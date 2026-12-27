# Workflow benchmarks

Two different questions get called "how fast is it", and they have different answers.

A **compile** is routing and prompt assembly: no provider, no network, microseconds. A **run** is
one provider call: seconds, money, and a variable you do not control. `scripts/bench_sectors.py`
measures both, and it never mixes them in one column.

```bash
# Free and offline: what each sector's context costs and how long assembling it takes.
python scripts/bench_sectors.py

# One domain, or one sector. A sector may be given bare or as domain/sector.
python scripts/bench_sectors.py --domain che
python scripts/bench_sectors.py --sector eecs/digital_silicon
python scripts/bench_sectors.py --sector power_energy --sector quantum

# Price the corpus before spending anything. No price file entry is needed.
python scripts/bench_sectors.py --price-in 3 --price-out 15

# Spend, with a guard: refuses when the projection is unknown or over --max-usd.
python scripts/bench_sectors.py --live --price-in 3 --price-out 15 --max-usd 2

# A latency distribution rather than one sample per case.
python scripts/bench_sectors.py --live --repeat 5
```

## The corpus

`benchmarks/sectors.yaml` is the single source for the benchmark and for `tests/test_sectors.py`.
Each case names its domain pack, its sector within that domain, and the exact routing the router
must produce:

```yaml
version: 2
cases:
  - domain: eecs
    sector: power_energy
    prompt: "Estimate core loss and check saturation flux for a flyback transformer at 100 kHz"
    skills: [power_magnetics]
  - domain: che
    sector: separations
    prompt: "Plot the crystal size distribution and confirm the MSMPR slope"
    skills: [crystallization]
```

`domain` is required because a sector id is only unique inside a domain: `methods` exists in both
`eecs` and `che` and means different things in each. Every table therefore labels rows
`domain/sector`, and the live summary groups on the pair so two domains never merge.

Because the tests assert the same expectations, a benchmark number cannot come from a prompt that
routed somewhere unexpected. If you change a trigger, `pytest tests/test_sectors.py` fails before
the benchmark can produce a misleading table. If you add a workflow, the tests fail until it
declares a `sector` and appears in the corpus, so no sector silently reports a missing row.

## What the offline table tells you

| Column | Meaning |
|---|---|
| `Workflows` | how many workflows the sector exposes |
| `Mean tokens` | routed system-prompt tokens, the context each answer in that sector buys |
| `Compile p50` / `p95` | wall time to route and assemble the prompt |

The token column is the lever you control. The compile columns are a floor, not a target: they say
how much of an answer's latency is the harness, which is usually negligible next to the provider.

Compile timing warms up first (`--warmup`, default one pass) because the first call in a process
pays a one-time cost that would otherwise land in the tail and be read as a slow sector. Use
`--warmup 0` if cold-start latency is what you actually want.

## What a live run tells you

`--live` sends every selected case to the configured provider with the disk cache off, so a number
is a real answer and not a cache hit. Per sector it reports mean, p50, p95 and max latency, output
tokens, and output tokens per second, plus a cost column when the model is priced.

Three rules keep the cost honest:

1. **An unpriced model reports tokens, not dollars.** Add the rate to `benchmarks/prices.yaml`
   (dollars per million tokens) or pass `--price-in`/`--price-out`. Guessing a rate would make the
   number unfalsifiable, which is worse than having no number.
2. **A partially priced run reports no total.** If any call in the run is unpriced, the summed cost
   is withheld rather than silently omitting it.
3. **`--live` is a decision.** The run prints its projection and refuses to start when the price is
   unknown or the projection exceeds `--max-usd` (default 10) unless `--yes` is passed.

The projection assumes `--output-tokens` output tokens per answer (default 800). Output length is
the dominant term in cost and the thing you can least predict, so it is a stated assumption rather
than a hidden one. Set it from a first run's measured output tokens to make the next projection
accurate.

## Reading a result

- **Compare sectors within one model.** Latency and price are properties of the provider, not of
  the workflow. A sector is not "faster" than another across models.
- **Compare token counts across everything.** Routed prompt tokens are deterministic for a given
  workflow, so the token table reproduces exactly; the latency table does not.
- **Treat a single sample as a single sample.** `--repeat 5` before quoting a p95; one call per case
  gives you one data point, and provider latency is heavy-tailed.
- **Check the finish reason.** A truncated answer (`finish reason: length`) is cheap and useless.
  The script reports the reason per row so a fast sector is not a truncated one in disguise.

## Writing the numbers down

`--json PATH` writes the raw samples: prompt, sector, workflow, routed tokens, compile time, and
for a live run the latency, token counts, cost and finish reason per call. Publish that file
alongside any summary so a reader can recompute the table instead of trusting it.

[sector-baseline.md](sector-baseline.md) is the committed snapshot of the offline half, and the CI
`benchmark` job regenerates it on every push so the numbers cannot quietly rot.
