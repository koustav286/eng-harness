# eng-harness

An LLM-agnostic command-line harness for engineering research. It reads your question, loads only
the domain rules and skills the question needs. Native, compatible and custom HTTP profiles share
the same prompts. An opt-in EECS execution plane verifies simulated results and records evidence.
It also reduces token usage automatically by compacting terminal output and MCP results, without
model calls.

| Domain | Covers | Skills |
|---|---|---|
| `eecs` | circuits, power, digital design, embedded, control, signals, robotics, algorithms, quantum | [EECS workflows](#eecs-workflows) |
| `che` | thermodynamics, kinetics, transport, separations, process design, safety, materials | [Chemical engineering workflows](#chemical-engineering-workflows) |
| `mech` | statics, dynamics, FEA, fluids, tolerancing | `derivation_check` `fea_verification` `experiment_design` |
| `tex` | LaTeX papers, equations, TikZ/PGFPlots, BibTeX, IEEE/ACM/Nature | `paper_structure` `equation_format` `figure_tikz` `bib_cleanup` |

## Install

Requires Python 3.10+. The analog and KiCad paths drive two external programs, `ngspice` and
`kicad-cli`; `eng-harness doctor` finds them and prints the install command for your platform.

```bash
git clone https://github.com/koustav286/eng-harness && cd eng-harness
pip install -e .
eng-harness doctor               # is ngspice here? is kicad-cli here? how to fix it
eng-harness doctor --install     # install a missing tool with the platform package manager
```

**Model credentials are not configuration.** The harness runs inside your agent and uses the
credential that agent already holds: `rtk-proxy`, Claude Code, Codex and friends terminate the
provider connection, so nothing here asks for an API key, stores one, or writes one into
`config.yaml`. There is no key to paste and none to rotate. `eng-harness run --export-prompt`
works with no account at all. The KiCad and ngspice paths never touch the network.

## Use

```bash
# Infer domain and skill from the question
eng-harness run --auto "Compare heat exchanger fouling models for crude preheat trains"

# Choose them yourself
eng-harness run --domain eecs --skill derivation_check "Verify stability of ..."

# See the exact system prompt without calling a model
eng-harness run --dry-run "Is my finite element mesh converged at the fillet?"

# Switch provider or model
eng-harness run --provider local --model qwen3 "..."

# Add literature (UTF-8 text). --digest condenses each chunk once, then reuses it from cache
eng-harness run --context paper1.txt --context paper2.txt --digest "Compare the two rate laws"

eng-harness providers          # model API profiles
eng-harness list               # domains, skills, token footprints
eng-harness add-domain aero    # scaffold ./domains/aero
```

The answer goes to stdout. The routing decision and the provider's token counts go to stderr, so
`eng-harness run ... > answer.md` saves only the answer. The exit code is non-zero if the answer was
cut off or refused.

Settings live in [`config.yaml`](config.yaml): provider, models, output limit, effort, budgets, cache.
See [model API profiles](docs/providers.md) for custom endpoints, streaming, gateways and offline
prompt export. A profile names an environment variable, never a secret, and the default profile
expects the credential to arrive from the agent the harness runs inside.

## Analog circuits: simulate, then prove

The circuit core drives a real ngspice binary. A deck is untrusted input, so it is validated
against an allowlist before anything runs: no `.include`, no `.lib`, no `.control` block, no
`!` shell escape, no `system()`, with byte and device counts bounded.

```bash
eng-harness doctor                                   # is ngspice here, and how to install it
eng-harness spice families                           # topologies with closed-form checks
eng-harness spice design rc_lowpass --param r=1k --param c=100n
eng-harness spice check my.cir                       # validate a deck, run nothing
eng-harness spice run my.cir --keep                  # simulate, keep deck, log and raw file
```

`spice design` synthesizes the netlist from the component values, runs ngspice, parses the
`.raw` plot (binary or ASCII), and compares the measurement with the textbook formula for that
topology. The expected value is computed in Python, independently of the simulator, so a
disagreeing run exits non-zero instead of being reported as a success.

| Family | Check |
|---|---|
| `rc_lowpass` | corner frequency against `1/(2πRC)` |
| `resistor_divider` | output voltage against `Vin·R2/(R1+R2)` |
| `inverting_amp` | gain against `-Rf/Rin` |
| `sallen_key` | `f0` and the gain at `f0` against `Q` |

## KiCad: no invented parts

Language models invent plausible-looking symbols and footprints. This build refuses them.
Every `lib_id` and every `Footprint` property is resolved against the KiCad libraries actually
installed on the machine. Anything that is not there is an error, and the only help offered is a
nearest match from the real index — the harness never makes a part up.

```bash
eng-harness kicad check board.kicad_sch      # unknown symbol/footprint, duplicate refs, empty values
eng-harness kicad symbols "op amp" -n 20     # search the installed symbol libraries
eng-harness kicad footprints SOT-23 -n 20
eng-harness kicad erc project.kicad_pro      # via kicad-cli
eng-harness kicad drc board.kicad_pcb
eng-harness kicad netlist board.kicad_sch --format spice
```

`kicad check` exits non-zero on a fabricated part, so a generated schematic cannot be reviewed
as if it were buildable.

## Automatic tool-output compaction

Use `eng-harness compact -- COMMAND` to reduce a command's output, or put the generated terminal
wrappers on PATH for automatic filtering. To compact MCP results, wrap the existing stdio server
with `eng-harness compact-mcp -- SERVER`. The [setup guide](docs/compaction.md) includes terminal,
Codex and Claude Code examples and a benchmark for tool-output savings.

## EECS workflows

36 workflows across ten practice sectors. `eng-harness list --sector <id>` shows one sector.

| Sector | Workflows |
|---|---|
| `power_energy` | `circuit_simulation` `power_systems` `power_magnetics` `grid_protection` `battery_management` `power_integrity` |
| `silicon_process` | `pcb_review` `pcb_fabrication` `device_pdk` `thermal_reliability` `emi_compliance` |
| `digital_silicon` | `rtl_verification` `digital_implementation` `hls_accelerators` `architecture_performance` `design_for_test` `register_map` `eda_interop` |
| `safety_security` | `functional_safety` `side_channel_analysis` `fault_injection` |
| `rf_photonics` | `signal_analysis` `rf_antenna` `serial_links` `comms_dsp` `photonics` |
| `sensing_edge` | `embedded_validation` `mems_sensor_fusion` `board_bringup` |
| `control_robotics` | `control_modeling` |
| `quantum` | `quantum_simulation` `quantum_hardware` |
| `agent_tooling` | `mcp_workflow_review` |
| `methods` | `derivation_check` `paper_to_code` `experiment_design` |

Every workflow answers the same four questions: what to record, what to do, which independent
oracle proves the result without trusting the tool, and what evidence to retain. The oracle is the
point. An antenna pattern must satisfy energy conservation, a PDN must be measured with a VNA at
the load site, a fault-injection campaign needs a zero-energy control arm, and a register map must
be decoded by a third parser. A tool's own report is a claim, not evidence.

```bash
eng-harness list --sector digital_silicon          # what this sector covers
eng-harness run --dry-run "Design MCP tool hooks for an ngspice netlist"
eng-harness run --domain eecs --skill rtl_verification --context fifo_spec.md "Plan checks for this FIFO"
eng-harness run --domain eecs --skill side_channel_analysis "Review this TVLA result"
```

These skills compile into model instructions and evidence templates. The separate execution plane
enforces its own checks independently of what fits in a prompt.

## Chemical engineering workflows

27 workflows across fifteen practice sectors.

| Sector | Workflows |
|---|---|
| `process_design` | `process_model` `reactor_scaleup` `flowsheet_convergence` `heat_integration` `cost_estimation` |
| `separations` | `extraction_staging` `adsorption_cycles` `crystallization` `membrane_separation` |
| `thermodynamics` | `property_prediction` `phase_equilibria` |
| `kinetics_catalysis` | `catalysis_kinetics` `catalyst_deactivation` |
| `process_safety` | `hazop_lopa` `relief_sizing` |
| `sustainability` | `lca_accounting` `wastewater_treatment` |
| `transport_cfd` | `cfd_verification` |
| `process_control` | `loop_tuning` |
| `materials_corrosion` | `corrosion_materials` |
| `polymers` | `polymer_rheology` |
| `electrochemistry` | `electrode_kinetics` |
| `bioprocess` | `fermentation` |
| `particle_technology` | `solids_handling` |
| `experimentation` | `pilot_doe` |
| `methods` | `literature_synthesis` `derivation_check` |

The oracle is physical rather than numerical, and the four questions are the same. A flash must
pass a tangent-plane-distance test, a rate is not intrinsic until a Weisz-Prater criterion passes,
an MSMPR distribution must plot as a straight line, a life-cycle figure must close its elemental
carbon balance, and a control loop is not an independent protection layer. A converged solver
residual is not a converged solution — verification and validation are stated separately.

```bash
eng-harness list --sector separations
eng-harness run --domain che --skill phase_equilibria "Is this flash split stable?"
eng-harness run --domain che --skill hazop_lopa "Check the safeguard independence for this node"
```

## EECS simulation and evidence

```bash
eng-harness catalog validate
eng-harness execute examples/rc-plan.json --config examples/phase1.yaml --execute
eng-harness evidence verify RUN_ID --config examples/phase1.yaml
```

Phase 1 supports a bounded RC step-response simulator and an approval-gated fake device. Both
produce verifiable evidence. See the [execution guide](docs/execution.md) for configuration,
compatibility, trust boundaries, safety and retention, and the [100-item coverage report](docs/coverage.md)
for external references and open verification work.

## Parts: the catalog, not memory

A model will quote a part number that looks right and does not exist. `eng-harness parts` asks
DigiKey's Product Search API v4 instead, so the price, the stock figure and the datasheet link
come from the vendor rather than from a plausible-sounding guess.

```bash
eng-harness parts search "LM358 SOIC" -n 5
eng-harness parts show LM358DR
eng-harness parts sources      # which EDA library sources a tool may fetch itself
eng-harness parts mcp          # serve the catalog over MCP on stdio
```

Credentials are the agent's: `DIGIKEY_CLIENT_ID` and `DIGIKEY_CLIENT_SECRET` arrive from whatever
launches the command, and nothing is written to disk or to `config.yaml`. There is no official
DigiKey MCP server, so this is the vendor's own API; the MCP server here exposes `search_parts`,
`get_part` and `library_sources`.

Two backends speak that API. With `pip install 'eng-harness[digikey]'` the maintained
[`digikey-api`](https://github.com/peeter123/digikey-api) package is used, whose models are
generated from DigiKey's v4 OpenAPI documents; without it, the built-in HTTP client is used and no
extra dependency is installed. `parts sources` prints which one is active, and
`ENG_HARNESS_PARTS_BACKEND=library|http` pins the choice when a machine has both.

Library **files** are a separate question, and `parts sources` answers it without flattery:
KiCad's own libraries are already local and authoritative, SnapEDA and SamacSys hand files over
through a signed-in browser download, Ultra Librarian is a commercial arrangement. A downloaded
file goes through `eng-harness kicad import`, which parses it, refuses anything that would add
nothing, and prints the library id plus the environment variables that make the gate see it.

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
5. **Execute.** An explicitly enabled, separate command runs allowlisted simulated plans and verifies results.

## Token savings

System-prompt tokens over the 22 queries in `benchmarks/queries.yaml`, counted with `o200k_base`:

| System prompt | Mean tokens | Routed saves |
|---|---|---|
| All domains loaded | 13246 | 95% |
| Whole matching domain(s) | 4857 | 88% |
| **Routed** | **602** (541-814) | |

The library grew from 22 EECS workflows to 36 EECS and 27 chemical-engineering workflows while the
routed prompt stayed flat: 597 to 602 tokens, against an everything-loaded baseline that went from
5206 to 13246. Only the selected workflow is paid for, which is why breadth here is cheap and a
wide prompt is not.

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
3. **Check and open a pull request:** `python scripts/validate_domains.py`. It verifies the schema,
   duplicate triggers, unlisted files, and every token cap. CI runs the same script.

Set `cross_cutting: true` for a domain such as `tex` that should accompany a subject, not compete
with it. To keep private domains elsewhere, list their parent folder under `domain_dirs`.

## Development

```bash
pip install -e ".[dev]"
pytest && ruff check . && ruff format --check . && mypy
```

The simulator and library tests skip themselves when `ngspice` or `kicad-cli` is absent, so the
suite passes on a bare machine and proves more where the tools are installed. CI installs
`ngspice`, so the analog path is exercised on every push.

For an EECS change, also run `eng-harness catalog validate` and regenerate
`docs/coverage.md` with `eng-harness catalog report > docs/coverage.md`. Link implemented or
simulated catalog claims to the specific tests that reproduce them. Use `eng-harness catalog validate --previous old-catalog.json`
when changing a status. Update the evidence and
compatibility documentation when a runtime boundary changes.

Token counting downloads the `tiktoken` encoding on first use. Offline, counts are estimates and
`eng-harness list` says so.

## License

[MIT](LICENSE)
