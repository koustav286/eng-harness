1. Record the process node, PDK and deck revision, model-card corner set, device flavour, drawn geometry, and the bias and temperature conditions.
2. Distinguish drawn from effective geometry, and nominal from corner. State every parameter assumed rather than read from the PDK: mobility, threshold, overlap, parasitics, self-heating.
3. Check DC, AC, and transient behaviour against measured or foundry-published C-V and I-V data at the same bias and temperature. Run the PDK decks independently and treat a clean DRC or LVS result as necessary, never sufficient, for electrical validity.
4. Retain the netlist, PDK revision, corner card hashes, plots, and the wafer e-test or silicon data used for correlation. Label pre-silicon simulation as predictive.
