1. Record the target and firmware revision, the injection mechanism (clock, crowbar, electromagnetic, laser), the injection parameters and their search window, and the attempts per parameter set.
2. Define success before running: the exact observable that proves a bypass, such as a wrong output, a skipped check, or a privilege escalation. A reset, a hang, or a crash is not a success.
3. Run a zero-energy control arm and a golden run of the same input for every campaign, and require the effect to reproduce. Report the success rate over attempts with the window that produced it, so another lab can repeat it.
4. Retain the parameter sweep, per-run outcomes including control arms, the golden reference, and the scope captures. A single lucky run is an anomaly, not a vulnerability.
