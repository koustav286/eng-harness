1. Record the material system, wavelength range, waveguide cross-section and group index, port definitions and mode order, and the simulation method.
2. Keep dB and dB per unit length distinct, and never add insertion loss and propagation loss without converting. Retain the wavelength dependence of couplers and splitters instead of one number.
3. Assemble the circuit S-matrix from the components and check it is unitary and energy-conserving at every wavelength. Compare a canonical element, such as a ring or a slab, against the analytic Airy or transfer-matrix solution before trusting the full circuit.
4. Retain component S-parameter files with their wavelength grids, mode-solver settings, the assembly script, and the conservation check. Label unverified fabrication corners as such.
