# LaTeX & Technical Typesetting (`tex`)

Paper structure, equations, TikZ/PGFPlots, BibTeX, and publisher templates. **4 workflows.**

This pack is **cross-cutting**: it accompanies a subject domain rather than competing with it. Ask
about a reactor energy balance in LaTeX and you get `che` plus `tex`, not one or the other.

## Workflows

| Workflow | What it does | Output |
|---|---|---|
| `paper_structure` | Structure or restructure a paper for a given venue | `paper_skeleton.tex` |
| `equation_format` | Typeset and clean up equations, symbols, and units | free-form |
| `figure_tikz` | Produce TikZ diagrams and PGFPlots charts | free-form |
| `bib_cleanup` | Repair and normalize a bibliography file | `bib_report.md` |

## The oracle

Typesetting has one unambiguous oracle — it compiles, and it compiles under the venue's own class
without you having changed the class. The rest is convention that a document class already encodes.

| Workflow | Oracle |
|---|---|
| `paper_structure` | the target class compiles with no undefined references, and the section order matches the venue's own template |
| `equation_format` | the expression is dimensionally consistent and the rendered output is checked, not merely the source |
| `figure_tikz` | the figure compiles standalone and is legible at its final printed width |
| `bib_cleanup` | every entry resolves against the supplied or a verifiable source — a citation is never invented |

## Conventions the pack enforces

`primitives.md` is mostly about not fighting the class:

- output compilable LaTeX only, with required packages listed once; `hyperref` late, `cleveref`
  after it, and never a package the class already loads;
- `equation`, `align`, or `\[\]` — never `$$` or `eqnarray`; no blank line before a display, and it
  is punctuated as part of the sentence;
- variables italic, units and operators upright (`\mathrm`, `\operatorname`); one vector style
  throughout;
- `siunitx` v3 syntax, `\qty{3.2}{\mega\pascal}` — `\SI` is v2 and will not compile against v3;
- `\label` after `\caption`, prefixed `sec:` `eq:` `fig:` `tab:`, referenced with `~\cref` or
  `~\ref`;
- `booktabs` tables with no vertical rules and the caption above; figures as vector PDF with the
  caption below, sized to `\linewidth` or `\columnwidth`;
- `IEEEtran` + `IEEEtran.bst`, `acmart` + `ACM-Reference-Format`, `sn-jnl` for Springer Nature — and
  never change margins, fonts, or spacing;
- escape `% & _ # $` in text, `--` for ranges, `~` before `\cite`.

A citation is never invented. If it is not supplied or verifiable, it is marked unverified.

## Commands

```bash
eng-harness list --domain tex
eng-harness run --domain tex --skill bib_cleanup --context refs.bib "Fix every citation"
eng-harness run --domain tex --skill figure_tikz "Draw a block diagram of the sensor fusion pipeline"
eng-harness run --domain che --skill process_model "Typeset the CSTR energy balance equation in LaTeX"
```

The last command is the cross-cutting case: `che` supplies the physics, `tex` supplies the
typesetting, and both are loaded.

## Budget

`primitives.md` measures **276** tokens against a cap of 299, and the domain budget is 900 for
primitives plus two skills plus their schemas. A single skills file is capped at 350 tokens.

Back to the [main README](../../README.md) for install, routing, and how to add a workflow.
