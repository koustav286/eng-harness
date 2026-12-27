# Electrical Engineering & Computer Science (`eecs`)

Circuits, power systems, digital design, signals, control, embedded systems, robotics, algorithms,
quantum simulation, and MCP workflows. **36 workflows across 10 practice sectors.**

Each workflow is a terse numbered checklist compiled into model instructions: what to record, what
to do, which independent oracle proves the result without trusting the tool, and what evidence to
retain. `eng-harness list --sector <id>` shows one sector.

## Workflows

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

## The oracle

The oracle is the point, and it is always independent of the thing being checked. A tool's own
report is a claim, not evidence.

| Workflow | Oracle |
|---|---|
| `rf_antenna` | integrate the far field over the sphere; radiated power must equal accepted power × (1 − reflected) |
| `power_integrity` | two-port shunt-through VNA sweep at the load site vs simulated Z(f) |
| `fault_injection` | zero-energy control arm plus a golden run; a crash is not a success |
| `functional_safety` | object-code MC/DC from an instruction trace, not source |
| `register_map` | a third independent parser decodes the specification table |
| `serial_links` | Kramers-Kronig causality, passivity σ_max(S) ≤ 1, reciprocity |
| `photonics` | unitarity of the assembled S-matrix vs the analytic Airy or transfer-matrix result |
| `design_for_test` | vectors fault-simulated on an independently fault-injected netlist with a second simulator |
| `board_bringup` | IEEE 1149.1 boundary scan plus a logic-analyser rail/reset/clock capture |
| `quantum_hardware` | gauge-invariant gate-set tomography with the SPAM bound removed |

## Analog circuits: simulate, then prove

The circuit core drives a real `ngspice` binary. A deck is untrusted input, so it is validated
against an allowlist before anything runs: no `.include`, no `.lib`, no `.control` block, no `!`
shell escape, no `system()`, with byte and device counts bounded.

```bash
eng-harness doctor                                   # is ngspice here, and how to install it
eng-harness spice families                           # topologies with closed-form checks
eng-harness spice design rc_lowpass --param r=1k --param c=100n
eng-harness spice check my.cir                       # validate a deck, run nothing
eng-harness spice run my.cir --keep                  # simulate, keep deck, log and raw file
```

`spice design` synthesizes the netlist from the component values, runs ngspice, parses the `.raw`
plot (binary or ASCII), and compares the measurement with the textbook formula for that topology.
The expected value is computed in Python, independently of the simulator, so a disagreeing run exits
non-zero instead of being reported as a success.

| Family | Check |
|---|---|
| `rc_lowpass` | corner frequency against `1/(2πRC)` |
| `resistor_divider` | output voltage against `Vin·R2/(R1+R2)` |
| `inverting_amp` | gain against `-Rf/Rin` |
| `sallen_key` | `f0` and the gain at `f0` against `Q` |

## KiCad: no invented parts

Language models invent plausible-looking symbols and footprints. This build refuses them. Every
`lib_id` and every `Footprint` property is resolved against the KiCad libraries actually installed
on the machine. Anything that is not there is an error, and the only help offered is a nearest match
from the real index — the harness never makes a part up.

```bash
eng-harness kicad check board.kicad_sch      # unknown symbol/footprint, duplicate refs, empty values
eng-harness kicad symbols "op amp" -n 20     # search the installed symbol libraries
eng-harness kicad footprints SOT-23 -n 20
eng-harness kicad erc project.kicad_pro      # via kicad-cli
eng-harness kicad drc board.kicad_pcb
eng-harness kicad netlist board.kicad_sch --format spice
```

`kicad check` exits non-zero on a fabricated part, so a generated schematic cannot be reviewed as
if it were buildable.

## Parts: the catalog, not memory

A model will quote a part number that looks right and does not exist. `eng-harness parts` asks
DigiKey's Product Search API v4 instead, so the price, the stock figure and the datasheet link come
from the vendor rather than from a plausible-sounding guess.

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
[`digikey-api`](https://github.com/peeter123/digikey-api) package is used, whose models are generated
from DigiKey's v4 OpenAPI documents; without it, the built-in HTTP client is used and no extra
dependency is installed. `parts sources` prints which one is active, and
`ENG_HARNESS_PARTS_BACKEND=library|http` pins the choice when a machine has both.

Library **files** are a separate question, and `parts sources` answers it without flattery: KiCad's
own libraries are already local and authoritative, SnapEDA and SamacSys hand files over through a
signed-in browser download, Ultra Librarian is a commercial arrangement. A downloaded file goes
through `eng-harness kicad import`, which parses it, refuses anything that would add nothing, and
prints the library id plus the environment variables that make the gate see it.

## Simulation and evidence plane

```bash
eng-harness catalog validate
eng-harness execute examples/rc-plan.json --config examples/phase1.yaml --execute
eng-harness evidence verify RUN_ID --config examples/phase1.yaml
```

Phase 1 supports a bounded RC step-response simulator and an approval-gated fake device. Both
produce verifiable evidence. See the [execution guide](../../docs/execution.md) for configuration,
compatibility, trust boundaries, safety and retention, and the
[100-item coverage report](../../docs/coverage.md) for external references and open verification
work.

For a change to this pack, also run `eng-harness catalog validate` and regenerate the coverage
report with `eng-harness catalog report > docs/coverage.md`. Link implemented or simulated catalog
claims to the specific tests that reproduce them, and use
`eng-harness catalog validate --previous old-catalog.json` when changing a status.

## Commands

```bash
eng-harness list --sector digital_silicon          # what this sector covers
eng-harness run --dry-run "Design MCP tool hooks for an ngspice netlist"
eng-harness run --domain eecs --skill rtl_verification --context fifo_spec.md "Plan checks for this FIFO"
eng-harness run --domain eecs --skill side_channel_analysis "Review this TVLA result"
```

## Budget

`primitives.md` measures **298** tokens against a cap of 299, and the domain budget is 900 for
primitives plus two skills plus their schemas. A single skills file is capped at 350 tokens.

Back to the [main README](../../README.md) for install, routing, and how to add a workflow.
