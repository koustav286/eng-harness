# eng-harness

An LLM-agnostic command-line harness for engineering research. It reads your question, loads only
the domain rules and skills the question needs. Native, compatible and custom HTTP profiles share
the same prompts. An opt-in execution plane verifies simulated results and records evidence. It also
reduces token usage automatically by compacting terminal output and MCP results, without model calls.

Four field packs ship in the box. Each has its own README covering its sectors, workflows, and the
oracle each workflow is verified against.

| Pack | Covers | Workflows |
|---|---|---|
| [`eecs`](domains/eecs/README.md) | circuits, power, digital design, embedded, control, signals, robotics, quantum, MCP | 36 across 10 sectors |
| [`che`](domains/che/README.md) | thermodynamics, kinetics, transport, separations, process design, safety, materials | 27 across 15 sectors |
| [`mech`](domains/mech/README.md) | statics, dynamics, FEA, fluids, tolerancing | 3 |
| [`tex`](domains/tex/README.md) | LaTeX papers, equations, TikZ/PGFPlots, BibTeX, IEEE/ACM/Nature | 4, cross-cutting |

`eng-harness list` prints every installed workflow with its token footprint, and
`eng-harness list --sector <id>` narrows to one practice sector.

## Install

Requires Python 3.10+. Some paths drive external programs — `ngspice` for circuit simulation and
`kicad-cli` for board checks — and `eng-harness doctor` finds them and prints the install command for
your platform.

```bash
git clone https://github.com/koustav286/eng-harness && cd eng-harness
pip install -e .
eng-harness doctor               # is ngspice here? is kicad-cli here? how to fix it
eng-harness doctor --install     # install a missing tool with the platform package manager
```

**Model credentials are not configuration.** The harness runs inside your agent and uses the
credential that agent already holds: `rtk-proxy`, Claude Code, Codex and friends terminate the
provider connection, so nothing here asks for an API key, stores one, or writes one into
`config.yaml`. There is no key to paste and none to rotate. `eng-harness run --export-prompt` works
with no account at all.

## Use

```bash
# Infer domain and skill from the question, in any field
eng-harness run --auto "Compare heat exchanger fouling models for crude preheat trains"
eng-harness run --auto "Estimate core loss and check saturation flux for a flyback transformer"
eng-harness run --auto "Is my finite element mesh converged at the fillet?"

# Choose them yourself
eng-harness run --domain che --skill phase_equilibria "Is this flash split stable?"
eng-harness run --domain eecs --skill rtl_verification "Plan checks for this FIFO"
eng-harness run --domain tex --skill bib_cleanup --context refs.bib "Fix every citation"

# See the exact system prompt without calling a model
eng-harness run --dry-run "Is my finite element mesh converged at the fillet?"

# Switch provider or model
eng-harness run --provider local --model qwen3 "..."

# Add literature (UTF-8 text). --digest condenses each chunk once, then reuses it from cache
eng-harness run --context paper1.txt --context paper2.txt --digest "Compare the two rate laws"
```

The answer goes to stdout. The routing decision and the provider's token counts go to stderr, so
`eng-harness run ... > answer.md` saves only the answer. The exit code is non-zero if the answer was
cut off or refused.

Settings live in [`config.yaml`](config.yaml): provider, models, output limit, effort, budgets, cache.
See [model API profiles](docs/providers.md) for custom endpoints, streaming, gateways and offline
prompt export. A profile names an environment variable, never a secret, and the default profile
expects the credential to arrive from the agent the harness runs inside.

## Automatic tool-output compaction

Use `eng-harness compact -- COMMAND` to reduce a command's output, or put the generated terminal
wrappers on PATH for automatic filtering. To compact MCP results, wrap the existing stdio server
with `eng-harness compact-mcp -- SERVER`. The [setup guide](docs/compaction.md) includes terminal,
Codex and Claude Code examples and a benchmark for tool-output savings.

This is independent of the field packs: it works with no domain loaded.

## How it works

1. **Route.** The prompt is matched against trigger keywords in each `manifest.yaml`, with simple
   stemming. At most two domains and two skills are chosen. If nothing matches, nothing is loaded.
2. **Compile.** Comments and spare whitespace are removed. A module over its limit fails the run (or
   warns, with `on_exceed: warn`). If the whole prompt is over `max_system_tokens`, the weakest skill
   is dropped and reported.
3. **Cache.** Finished answers and digests are stored on disk, keyed by a hash of the full request.
   Repeating a run costs nothing; use `--no-cache` for a fresh answer. Entries are plaintext in
   `.eng-harness/cache`, so treat that folder as confidential if your prompts are.
4. **Call.** Translate the prompt into the selected provider profile over HTTP.
5. **Execute.** An explicitly enabled, separate command runs allowlisted simulated plans and
   verifies results.

Every workflow in every pack answers the same four questions: what to record, what to do, which
**independent oracle** proves the result without trusting the tool, and what evidence to retain. A
tool's own report is a claim, not evidence. What counts as an oracle differs by field — a closed-form
formula or a conservation law in `eecs` and `che`, a hand calculation and a mesh-convergence study in
`mech`, a clean compile under the venue's own class in `tex` — and each pack's README states it.

## Token savings

System-prompt tokens over the 22 queries in `benchmarks/queries.yaml`, counted with `o200k_base`:

| System prompt | Mean tokens | Routed saves |
|---|---|---|
| All domains loaded | 13246 | 95% |
| Whole matching domain(s) | 4857 | 88% |
| **Routed** | **602** (541-814) | |

Only the selected workflow is paid for. The library grew from **23 workflows to 70** — `eecs` from
13 to 36 and `che` from 3 to 27, with `mech` and `tex` unchanged — while the routed prompt moved from
597 to 602 tokens, against an everything-loaded baseline that went from 5206 to 13246. That is why
breadth here is cheap and a wide prompt is not.

Reproduce with `python scripts/benchmark.py`. What these numbers do and do not show:

- They compare against loading more of this same library. Against a bare question with no system
  prompt, the harness **adds** about 600 input tokens and must earn them back with shorter output.
- Output savings have not been measured yet. `python scripts/benchmark.py --live 5` measures them on
  your provider (10 paid requests).
- Other providers tokenize differently, so budgets are a yardstick. The usage line after each run is
  the provider's own count.

## Sector workflow benchmark

`scripts/bench_sectors.py` measures the labelled cases in `benchmarks/sectors.yaml` per
`domain/sector`. Offline is free: routed tokens and prompt-assembly time. `--live` adds real
latency, throughput and cost, with the disk cache off so nothing is a cache hit.

```bash
python scripts/bench_sectors.py                              # free: context cost per sector
python scripts/bench_sectors.py --domain eecs                 # one domain pack
python scripts/bench_sectors.py --price-in 3 --price-out 15  # price the corpus, spend nothing
python scripts/bench_sectors.py --live --max-usd 2           # spend, with a guard
```

An unpriced model reports tokens and refuses to invent a rate: add the dollars per million tokens to
[`benchmarks/prices.yaml`](benchmarks/prices.yaml) or pass `--price-in`/`--price-out`. `--live`
prints its projection and will not start when the price is unknown or over `--max-usd` without
`--yes`. See [the benchmark guide](docs/benchmarks.md) for what the columns do and do not show, and
[the recorded baseline](docs/sector-baseline.md) for the current numbers.

## How to contribute a new field

No Python changes are needed.

1. **Scaffold:** `eng-harness add-domain aero`
2. **Fill in** `domains/aero/`:
   - `manifest.yaml`: trigger keywords, token budget, dependencies, skills
   - `primitives.md`: conventions and pitfalls a model gets wrong, under 300 tokens
   - `skills/<name>.md`: one workflow per file, up to 350 tokens
   - `schemas/`: optional output templates, up to 150 tokens
   - `README.md`: what the field covers and what its oracle is
3. **Tag each workflow** with a `sector` if the field is broad enough to have practice areas. The
   sector is documentation and measurement metadata; it never affects routing.
4. **Check and open a pull request:** `python scripts/validate_domains.py`. It verifies the schema,
   duplicate triggers, unlisted files, and every token cap. CI runs the same script.

Set `cross_cutting: true` for a domain such as `tex` that should accompany a subject, not compete
with it. To keep private domains elsewhere, list their parent folder under `domain_dirs`.

Trigger keywords are matched after stemming, and that has two traps worth knowing: a three-letter
trigger can collide with an inflected common word. `doe` stems the same as *does*, and `cod` stems
the same as *code*. Prefer a phrase over a short token.

## Development

```bash
pip install -e ".[dev]"
pytest && ruff check . && ruff format --check . && mypy
```

The simulator and library tests skip themselves when `ngspice` or `kicad-cli` is absent, so the suite
passes on a bare machine and proves more where the tools are installed. CI installs `ngspice`, so the
analog path is exercised on every push.

Pack-specific maintenance lives in each pack's README — for example the `eecs` catalog and coverage
report.

Token counting downloads the `tiktoken` encoding on first use. Offline, counts are estimates and
`eng-harness list` says so.

## License

[MIT](LICENSE)
