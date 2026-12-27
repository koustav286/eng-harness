# Mechanical Engineering (`mech`)

Statics, dynamics, finite elements, fluid mechanics, CAD and tolerancing. **3 workflows.**

Each workflow is a terse numbered checklist compiled into model instructions: what to record, what
to do, which independent oracle proves the result without trusting the tool, and what evidence to
retain.

## Workflows

| Workflow | What it does | Output |
|---|---|---|
| `derivation_check` | Verify a statics, dynamics, stress, or flow derivation | `check_table.md` |
| `fea_verification` | Plan or audit an FEA/CFD model and its convergence | `model_audit.md` |
| `experiment_design` | Plan a mechanical test with an uncertainty budget | free-form |

These three carry the field. Unlike `eecs` and `che`, this pack has no sector sub-division yet, so
`eng-harness list` shows it without a sector column.

## The oracle

A hand calculation brackets the numerical answer, and the bracket is what decides. A mesh that
converged is not a mesh that is correct, and a safety factor is meaningless without saying what it
applies to.

| Workflow | Oracle |
|---|---|
| `derivation_check` | the free-body diagram, the sign convention, and a limiting case that must reduce to a known result |
| `fea_verification` | mesh convergence on successively refined grids, plus a closed-form or handbook solution for the same geometry |
| `experiment_design` | an uncertainty budget that accounts for every gauge, fixture and repeat, not only the instrument's own figure |

## Conventions the pack enforces

`primitives.md` is where this field's traps live, and they are mostly unit and validity traps:

- SI, or N-mm-MPa-tonne in FEA (density t/mm³) — never mixed within one model;
- the free-body diagram comes first, with sign conventions stated;
- `σ=My/I`, `τ=Tr/J`, `τ=VQ/(Ib)` hold for linear elastic, away from loads; a stubby beam
  (`L/h < 10`) needs Timoshenko;
- Euler buckling `P=π²EI/(KL)²` is for elastic slender columns only;
- steel may show an endurance limit, aluminium does not;
- `Darcy f = 4 × Fanning`; laminar pipe flow is `64/Re`; Bernoulli needs steady, inviscid,
  incompressible flow along a streamline, and incompressible means `Ma < 0.3`;
- RANS near-wall treatment: `y⁺ ≈ 1` resolved, 30–300 wall function — name the model;
- tolerances cite ASME Y14.5 or ISO GPS; worst case is `Σ|t|`, RSS `√Σt²` assumes independent,
  centred processes.

## Commands

```bash
eng-harness list --domain mech
eng-harness run --domain mech --skill derivation_check "Check my buckling calculation for a pinned steel column"
eng-harness run --dry-run "Is my finite element mesh converged at the fillet?"
eng-harness run --domain mech --skill experiment_design --context rig.md "Plan the strain gauge test"
```

## Budget

`primitives.md` measures **295** tokens against a cap of 299, and the domain budget is 900 for
primitives plus two skills plus their schemas. A single skills file is capped at 350 tokens.

Back to the [main README](../../README.md) for install, routing, and how to add a workflow.
