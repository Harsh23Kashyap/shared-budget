# Publication-check portability

The first Linux CI run (49910183508, source head0be9ebc) passed frozen-file hashes and checkpoint-cost arithmetic, then failed an exact-array identity assertion on recomputed log10 differences. The original study ran on ARM macOS.

The publication checker now prints every maximum log-difference discrepancy and requires an absolute bound of8timesfloat64machineepsilon, with zero relative tolerance. Checksum/identifier comparisons remain exact. Median and interval checks retain their original1e-12absolute bounds. No saved outcomes, seeds, statistics or scientific source files were changed. This gate is for rounded floating-point calculations, not identity of evidence bytes. A CI discrepancy above the bound still fails.

The original frozen independent-assessment script is retained byte-for-byte as historical execution evidence; its exact log-array assertion may reject last-bit differences on another numerical platform. Use scripts/check_saved.py for the read-only portable publication gate. Fresh scientific results must still be retained separately and validated, never overwritten for portability.
