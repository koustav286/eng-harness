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

75 cases over 10 sectors in 1 domain(s), tokenizer exact.

## Cost of context, per sector

| Domain/sector | Workflows | Cases | Mean tokens | Max tokens | Compile p50 | Compile p95 |
|---|---|---|---|---|---|---|
| `eecs/agent_tooling` | 1 | 2 | 579 | 579 | 1960 us | 1980 us |
| `eecs/control_robotics` | 1 | 3 | 556 | 556 | 1937 us | 1946 us |
| `eecs/digital_silicon` | 7 | 14 | 603 | 638 | 1975 us | 2031 us |
| `eecs/methods` | 3 | 8 | 607 | 643 | 1992 us | 2060 us |
| `eecs/power_energy` | 6 | 12 | 613 | 653 | 1973 us | 3331 us |
| `eecs/quantum` | 2 | 4 | 586 | 616 | 1962 us | 2014 us |
| `eecs/rf_photonics` | 5 | 10 | 603 | 628 | 1996 us | 2201 us |
| `eecs/safety_security` | 3 | 6 | 616 | 618 | 2052 us | 2305 us |
| `eecs/sensing_edge` | 3 | 6 | 604 | 629 | 1982 us | 2016 us |
| `eecs/silicon_process` | 5 | 10 | 614 | 638 | 1975 us | 2019 us |

## Every workflow

| Domain/sector | Workflow | Cases | Tokens | Compile p50 |
|---|---|---|---|---|
| `eecs/agent_tooling` | `mcp_workflow_review` | 2 | 579 | 1960 us |
| `eecs/control_robotics` | `control_modeling` | 3 | 556 | 1937 us |
| `eecs/digital_silicon` | `architecture_performance` | 2 | 616 | 1999 us |
| `eecs/digital_silicon` | `design_for_test` | 2 | 616 | 1965 us |
| `eecs/digital_silicon` | `digital_implementation` | 2 | 560 | 1898 us |
| `eecs/digital_silicon` | `eda_interop` | 2 | 616 | 2006 us |
| `eecs/digital_silicon` | `hls_accelerators` | 2 | 638 | 2004 us |
| `eecs/digital_silicon` | `register_map` | 2 | 610 | 1992 us |
| `eecs/digital_silicon` | `rtl_verification` | 2 | 563 | 1936 us |
| `eecs/methods` | `derivation_check` | 3 | 643 | 2034 us |
| `eecs/methods` | `experiment_design` | 2 | 550 | 1860 us |
| `eecs/methods` | `paper_to_code` | 3 | 609 | 1963 us |
| `eecs/power_energy` | `battery_management` | 2 | 629 | 2014 us |
| `eecs/power_energy` | `circuit_simulation` | 2 | 569 | 1930 us |
| `eecs/power_energy` | `grid_protection` | 2 | 629 | 2026 us |
| `eecs/power_energy` | `power_integrity` | 2 | 624 | 1964 us |
| `eecs/power_energy` | `power_magnetics` | 2 | 653 | 3468 us |
| `eecs/power_energy` | `power_systems` | 2 | 574 | 1914 us |
| `eecs/quantum` | `quantum_hardware` | 2 | 616 | 2007 us |
| `eecs/quantum` | `quantum_simulation` | 2 | 555 | 1917 us |
| `eecs/rf_photonics` | `comms_dsp` | 2 | 599 | 1980 us |
| `eecs/rf_photonics` | `photonics` | 2 | 609 | 1978 us |
| `eecs/rf_photonics` | `rf_antenna` | 2 | 622 | 2037 us |
| `eecs/rf_photonics` | `serial_links` | 2 | 628 | 2073 us |
| `eecs/rf_photonics` | `signal_analysis` | 2 | 559 | 2108 us |
| `eecs/safety_security` | `fault_injection` | 2 | 615 | 2257 us |
| `eecs/safety_security` | `functional_safety` | 2 | 618 | 1976 us |
| `eecs/safety_security` | `side_channel_analysis` | 2 | 615 | 2052 us |
| `eecs/sensing_edge` | `board_bringup` | 2 | 629 | 1993 us |
| `eecs/sensing_edge` | `embedded_validation` | 2 | 570 | 1949 us |
| `eecs/sensing_edge` | `mems_sensor_fusion` | 2 | 612 | 2001 us |
| `eecs/silicon_process` | `device_pdk` | 2 | 617 | 1986 us |
| `eecs/silicon_process` | `emi_compliance` | 2 | 625 | 2000 us |
| `eecs/silicon_process` | `pcb_fabrication` | 2 | 638 | 1978 us |
| `eecs/silicon_process` | `pcb_review` | 2 | 565 | 1945 us |
| `eecs/silicon_process` | `thermal_reliability` | 2 | 623 | 1977 us |

## Projected cost of a live pass

`claude-opus-5-6` at $3.0/Mtok in and $15.0/Mtok out, assuming 800 output tokens per answer, 1 run(s) per case.

- 75 calls: $1.04
- mean per answer: $0.0138

Nothing was called. Compile time above is harness overhead, not model latency. Re-run with `--live` to measure real answers.
