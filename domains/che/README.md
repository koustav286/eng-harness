# Chemical Engineering (`che`)

Thermodynamics, reaction kinetics, transport phenomena, separations, process design, safety,
materials, and process modeling. **27 workflows across 15 practice sectors.**

Each workflow is a terse numbered checklist compiled into model instructions: what to record, what
to do, which independent oracle proves the result without trusting the tool, and what evidence to
retain. `eng-harness list --sector <id>` shows one sector.

## Workflows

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

## The oracle

The oracle is physical rather than numerical, and it is always outside the tool being checked: a
conservation law, a thermodynamic consistency relation, or a standard test method. A converged
solver residual is not a converged solution, so verification and validation are stated separately.

| Workflow | Oracle |
|---|---|
| `phase_equilibria` | tangent-plane-distance stability test plus a Herington or Gibbs-Duhem consistency test |
| `catalysis_kinetics` | Weisz-Prater and Madon-Boudart criteria; `k_f/k_r` must equal the independently computed `K` |
| `crystallization` | MSMPR population density must plot as a straight line, slope `−1/(Gτ)` |
| `heat_integration` | the problem-table cascade must equal the composite-curve overlap in every interval |
| `electrode_kinetics` | Faraday closure, `n(H₂) = ∫I dt / 2F`, plus a Lin-KK check on the impedance |
| `corrosion_materials` | gravimetric coupon mass loss (ASTM G1) against `i_corr` from Stern-Geary, within 2× |
| `lca_accounting` | elemental carbon balance between feedstock, product and emitted CO₂ |
| `loop_tuning` | the achieved closed-loop time constant must equal the λ chosen for the tuning |
| `hazop_lopa` | a control loop is not an independent protection layer; credit only a stated proof-test interval |
| `relief_sizing` | homogeneous-equilibrium two-phase flux against the code method, and the header back pressure |
| `cfd_verification` | three-grid grid-convergence index and manufactured solutions, kept apart from validation |
| `wastewater_treatment` | organic, nitrogen and solids closure, including the reject-liquor recycle |
| `adsorption_cycles` | the area above the breakthrough curve must equal the bed loading, at cyclic steady state |
| `property_prediction` | the Clausius-Clapeyron slope of ln P against 1/T must equal `−ΔH_vap/R` |

## Conventions the pack enforces

`primitives.md` carries only what applies across the whole field, and each workflow carries its own
sector specifics:

- reference state, reference temperature, and whether an energy basis is higher or lower heating value;
- mass balance closed before the energy balance, elements before species;
- `k_f/k_r = K`, and Gibbs-Duhem constraining every activity model;
- CSTR and PFR design equations with the gas-phase mole change and pressure drop included;
- flux laws with the length scale, property temperature, and `Re`/`Pr` range of any correlation;
- a rate is not intrinsic until Weisz-Prater and Mears pass.

Two phrases are deliberately **not** triggers for this pack, because the router's stemmer collides
them with unrelated words: `doe` stems like `does`, and `cod` stems like `code`. The skills say
"design of experiments" and "chemical oxygen demand" instead.

## Commands

```bash
eng-harness list --sector separations
eng-harness run --domain che --skill phase_equilibria "Is this flash split stable?"
eng-harness run --domain che --skill hazop_lopa "Check the safeguard independence for this node"
eng-harness run --dry-run "Check the minimum outlet for this hopper"
```

## Budget

`primitives.md` measures **276** tokens against a cap of 299, and the domain budget is 900 for
primitives plus two skills plus their schemas. A single skills file is capped at 350 tokens. The
heaviest pair, `phase_equilibria` and `catalysis_kinetics`, compiles to 826 with primitives.

Back to the [main README](../../README.md) for install, routing, and how to add a workflow.
