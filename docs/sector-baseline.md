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

75 cases over 10 sectors, tokenizer exact.

## Cost of context, per sector

| Sector | Workflows | Cases | Mean tokens | Max tokens | Compile p50 | Compile p95 |
|---|---|---|---|---|---|---|
| `agent_tooling` | 1 | 2 | 579 | 579 | 1930 us | 1951 us |
| `control_robotics` | 1 | 3 | 556 | 556 | 1904 us | 1946 us |
| `digital_silicon` | 7 | 14 | 603 | 638 | 1975 us | 2020 us |
| `methods` | 3 | 8 | 607 | 643 | 1992 us | 2044 us |
| `power_energy` | 6 | 12 | 613 | 653 | 2025 us | 3420 us |
| `quantum` | 2 | 4 | 586 | 616 | 1942 us | 1974 us |
| `rf_photonics` | 5 | 10 | 603 | 628 | 1970 us | 2015 us |
| `safety_security` | 3 | 6 | 616 | 618 | 1995 us | 2026 us |
| `sensing_edge` | 3 | 6 | 604 | 629 | 1986 us | 2001 us |
| `silicon_process` | 5 | 10 | 614 | 638 | 1995 us | 2028 us |

## Every workflow

| Sector | Workflow | Cases | Tokens | Compile p50 |
|---|---|---|---|---|
| `agent_tooling` | `mcp_workflow_review` | 2 | 579 | 1930 us |
| `control_robotics` | `control_modeling` | 3 | 556 | 1904 us |
| `digital_silicon` | `architecture_performance` | 2 | 616 | 1964 us |
| `digital_silicon` | `design_for_test` | 2 | 616 | 1988 us |
| `digital_silicon` | `digital_implementation` | 2 | 560 | 1950 us |
| `digital_silicon` | `eda_interop` | 2 | 616 | 2013 us |
| `digital_silicon` | `hls_accelerators` | 2 | 638 | 1981 us |
| `digital_silicon` | `register_map` | 2 | 610 | 1987 us |
| `digital_silicon` | `rtl_verification` | 2 | 563 | 1939 us |
| `methods` | `derivation_check` | 3 | 643 | 2043 us |
| `methods` | `experiment_design` | 2 | 550 | 1852 us |
| `methods` | `paper_to_code` | 3 | 609 | 1973 us |
| `power_energy` | `battery_management` | 2 | 629 | 2067 us |
| `power_energy` | `circuit_simulation` | 2 | 569 | 1947 us |
| `power_energy` | `grid_protection` | 2 | 629 | 2065 us |
| `power_energy` | `power_integrity` | 2 | 624 | 2028 us |
| `power_energy` | `power_magnetics` | 2 | 653 | 3562 us |
| `power_energy` | `power_systems` | 2 | 574 | 1943 us |
| `quantum` | `quantum_hardware` | 2 | 616 | 1971 us |
| `quantum` | `quantum_simulation` | 2 | 555 | 1906 us |
| `rf_photonics` | `comms_dsp` | 2 | 599 | 1968 us |
| `rf_photonics` | `photonics` | 2 | 609 | 1984 us |
| `rf_photonics` | `rf_antenna` | 2 | 622 | 1996 us |
| `rf_photonics` | `serial_links` | 2 | 628 | 1990 us |
| `rf_photonics` | `signal_analysis` | 2 | 559 | 1924 us |
| `safety_security` | `fault_injection` | 2 | 615 | 1979 us |
| `safety_security` | `functional_safety` | 2 | 618 | 1995 us |
| `safety_security` | `side_channel_analysis` | 2 | 615 | 1996 us |
| `sensing_edge` | `board_bringup` | 2 | 629 | 1995 us |
| `sensing_edge` | `embedded_validation` | 2 | 570 | 1919 us |
| `sensing_edge` | `mems_sensor_fusion` | 2 | 612 | 1991 us |
| `silicon_process` | `device_pdk` | 2 | 617 | 1994 us |
| `silicon_process` | `emi_compliance` | 2 | 625 | 1989 us |
| `silicon_process` | `pcb_fabrication` | 2 | 638 | 2014 us |
| `silicon_process` | `pcb_review` | 2 | 565 | 1929 us |
| `silicon_process` | `thermal_reliability` | 2 | 623 | 2018 us |

## Projected cost of a live pass

`claude-opus-5-6` at $3.0/Mtok in and $15.0/Mtok out, assuming 800 output tokens per answer, 1 run(s) per case.

- 75 calls: $1.04
- mean per answer: $0.0138

Nothing was called. Compile time above is harness overhead, not model latency. Re-run with `--live` to measure real answers.
