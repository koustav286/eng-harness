1. Record the fault model and its assumptions, the scan architecture, clock domains, test-mode entry, and the stuck-at versus transition-delay split.
2. Report ATPG coverage as a claim until it excludes untestable, black-box, and X-pessimistic faults. State the pattern count together with the tester pin and memory limits; never quote a count the tester cannot load.
3. Fault-simulate the returned vectors against an independently fault-injected copy of the gate-level design with a second simulator, and confirm both the coverage and the untestable list. Spot-check a sample of vectors on the physical tester before release.
4. Retain the test protocol or STIL files, coverage reports from both simulators, the fault list, built-in self-test configuration, and the tester correlation log.
