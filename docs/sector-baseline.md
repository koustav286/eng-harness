# Sector baseline

A recorded snapshot of the offline sector benchmark, so a future change has something to be
compared against. Compile time is machine-specific and will move; routed tokens are deterministic
for a given workflow and should not.

Regenerate with:

```bash
python scripts/bench_sectors.py --price-in 3 --price-out 15 > docs/sector-baseline.md
```

The dollar figures use $3/$15 per million tokens as a stated example rate, not a claim about any
provider. Replace `--price-in`/`--price-out` with the rate you actually pay, or drop them for a
token-only table. See [the benchmark guide](benchmarks.md).

# Sector workflow benchmark

143 cases over 25 sectors in 2 domain(s), tokenizer exact.

## Cost of context, per sector

| Domain/sector | Workflows | Cases | Mean tokens | Max tokens | Compile p50 | Compile p95 |
|---|---|---|---|---|---|---|
| `che/bioprocess` | 1 | 3 | 617 | 617 | 2188 us | 2200 us |
| `che/electrochemistry` | 1 | 2 | 631 | 631 | 2229 us | 2233 us |
| `che/experimentation` | 1 | 2 | 616 | 616 | 2171 us | 2175 us |
| `che/kinetics_catalysis` | 2 | 4 | 642 | 653 | 2229 us | 2333 us |
| `che/materials_corrosion` | 1 | 3 | 642 | 642 | 2217 us | 2286 us |
| `che/methods` | 2 | 5 | 597 | 601 | 2210 us | 2483 us |
| `che/particle_technology` | 1 | 2 | 622 | 622 | 2412 us | 2599 us |
| `che/polymers` | 1 | 2 | 632 | 632 | 2176 us | 2193 us |
| `che/process_control` | 1 | 3 | 630 | 630 | 2181 us | 2198 us |
| `che/process_design` | 5 | 12 | 606 | 642 | 2163 us | 2200 us |
| `che/process_safety` | 2 | 6 | 622 | 623 | 2165 us | 2222 us |
| `che/separations` | 4 | 10 | 625 | 644 | 2179 us | 2244 us |
| `che/sustainability` | 2 | 6 | 622 | 626 | 2197 us | 2268 us |
| `che/thermodynamics` | 2 | 5 | 655 | 665 | 2242 us | 2324 us |
| `che/transport_cfd` | 1 | 3 | 631 | 631 | 2209 us | 2209 us |
| `eecs/agent_tooling` | 1 | 2 | 579 | 579 | 2167 us | 2177 us |
| `eecs/control_robotics` | 1 | 3 | 556 | 556 | 2272 us | 6148 us |
| `eecs/digital_silicon` | 7 | 14 | 603 | 638 | 2250 us | 2698 us |
| `eecs/methods` | 3 | 8 | 607 | 643 | 2275 us | 2572 us |
| `eecs/power_energy` | 6 | 12 | 613 | 653 | 2252 us | 2320 us |
| `eecs/quantum` | 2 | 4 | 586 | 616 | 2226 us | 2278 us |
| `eecs/rf_photonics` | 5 | 10 | 603 | 628 | 2259 us | 2928 us |
| `eecs/safety_security` | 3 | 6 | 616 | 618 | 3336 us | 3376 us |
| `eecs/sensing_edge` | 3 | 6 | 604 | 629 | 2206 us | 2282 us |
| `eecs/silicon_process` | 5 | 10 | 614 | 638 | 2262 us | 2280 us |

## Every workflow

| Domain/sector | Workflow | Cases | Tokens | Compile p50 |
|---|---|---|---|---|
| `che/bioprocess` | `fermentation` | 3 | 617 | 2188 us |
| `che/electrochemistry` | `electrode_kinetics` | 2 | 631 | 2229 us |
| `che/experimentation` | `pilot_doe` | 2 | 616 | 2171 us |
| `che/kinetics_catalysis` | `catalysis_kinetics` | 2 | 653 | 2210 us |
| `che/kinetics_catalysis` | `catalyst_deactivation` | 2 | 630 | 2273 us |
| `che/materials_corrosion` | `corrosion_materials` | 3 | 642 | 2217 us |
| `che/methods` | `derivation_check` | 3 | 594 | 2248 us |
| `che/methods` | `literature_synthesis` | 2 | 601 | 2147 us |
| `che/particle_technology` | `solids_handling` | 2 | 622 | 2412 us |
| `che/polymers` | `polymer_rheology` | 2 | 632 | 2176 us |
| `che/process_control` | `loop_tuning` | 3 | 630 | 2181 us |
| `che/process_design` | `cost_estimation` | 3 | 623 | 2181 us |
| `che/process_design` | `flowsheet_convergence` | 2 | 621 | 2172 us |
| `che/process_design` | `heat_integration` | 3 | 600 | 2141 us |
| `che/process_design` | `process_model` | 2 | 541 | 2052 us |
| `che/process_design` | `reactor_scaleup` | 2 | 642 | 2174 us |
| `che/process_safety` | `hazop_lopa` | 3 | 623 | 2148 us |
| `che/process_safety` | `relief_sizing` | 3 | 621 | 2181 us |
| `che/separations` | `adsorption_cycles` | 3 | 610 | 2159 us |
| `che/separations` | `crystallization` | 3 | 638 | 2215 us |
| `che/separations` | `extraction_staging` | 2 | 644 | 2218 us |
| `che/separations` | `membrane_separation` | 2 | 607 | 2157 us |
| `che/sustainability` | `lca_accounting` | 3 | 618 | 2173 us |
| `che/sustainability` | `wastewater_treatment` | 3 | 626 | 2261 us |
| `che/thermodynamics` | `phase_equilibria` | 3 | 665 | 2242 us |
| `che/thermodynamics` | `property_prediction` | 2 | 641 | 2224 us |
| `che/transport_cfd` | `cfd_verification` | 3 | 631 | 2209 us |
| `eecs/agent_tooling` | `mcp_workflow_review` | 2 | 579 | 2167 us |
| `eecs/control_robotics` | `control_modeling` | 3 | 556 | 2272 us |
| `eecs/digital_silicon` | `architecture_performance` | 2 | 616 | 2256 us |
| `eecs/digital_silicon` | `design_for_test` | 2 | 616 | 2285 us |
| `eecs/digital_silicon` | `digital_implementation` | 2 | 560 | 2202 us |
| `eecs/digital_silicon` | `eda_interop` | 2 | 616 | 2869 us |
| `eecs/digital_silicon` | `hls_accelerators` | 2 | 638 | 2256 us |
| `eecs/digital_silicon` | `register_map` | 2 | 610 | 2190 us |
| `eecs/digital_silicon` | `rtl_verification` | 2 | 563 | 2203 us |
| `eecs/methods` | `derivation_check` | 3 | 643 | 2417 us |
| `eecs/methods` | `experiment_design` | 2 | 550 | 2109 us |
| `eecs/methods` | `paper_to_code` | 3 | 609 | 2260 us |
| `eecs/power_energy` | `battery_management` | 2 | 629 | 2253 us |
| `eecs/power_energy` | `circuit_simulation` | 2 | 569 | 2212 us |
| `eecs/power_energy` | `grid_protection` | 2 | 629 | 2288 us |
| `eecs/power_energy` | `power_integrity` | 2 | 624 | 2260 us |
| `eecs/power_energy` | `power_magnetics` | 2 | 653 | 2285 us |
| `eecs/power_energy` | `power_systems` | 2 | 574 | 2184 us |
| `eecs/quantum` | `quantum_hardware` | 2 | 616 | 2258 us |
| `eecs/quantum` | `quantum_simulation` | 2 | 555 | 2212 us |
| `eecs/rf_photonics` | `comms_dsp` | 2 | 599 | 2214 us |
| `eecs/rf_photonics` | `photonics` | 2 | 609 | 2247 us |
| `eecs/rf_photonics` | `rf_antenna` | 2 | 622 | 2259 us |
| `eecs/rf_photonics` | `serial_links` | 2 | 628 | 2279 us |
| `eecs/rf_photonics` | `signal_analysis` | 2 | 559 | 2892 us |
| `eecs/safety_security` | `fault_injection` | 2 | 615 | 3346 us |
| `eecs/safety_security` | `functional_safety` | 2 | 618 | 3336 us |
| `eecs/safety_security` | `side_channel_analysis` | 2 | 615 | 3316 us |
| `eecs/sensing_edge` | `board_bringup` | 2 | 629 | 2263 us |
| `eecs/sensing_edge` | `embedded_validation` | 2 | 570 | 2191 us |
| `eecs/sensing_edge` | `mems_sensor_fusion` | 2 | 612 | 2195 us |
| `eecs/silicon_process` | `device_pdk` | 2 | 617 | 2280 us |
| `eecs/silicon_process` | `emi_compliance` | 2 | 625 | 2260 us |
| `eecs/silicon_process` | `pcb_fabrication` | 2 | 638 | 2269 us |
| `eecs/silicon_process` | `pcb_review` | 2 | 565 | 2192 us |
| `eecs/silicon_process` | `thermal_reliability` | 2 | 623 | 2257 us |

## Projected cost of a live pass

`claude-opus-5-6` at $3.0/Mtok in and $15.0/Mtok out, assuming 800 output tokens per answer, 1 run(s) per case.

- 143 calls: $1.98
- mean per answer: $0.0138

Nothing was called. Compile time above is harness overhead, not model latency. Re-run with `--live` to measure real answers.
