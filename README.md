# Shared Budget

[Study website](https://harsh23kashyap.github.io/shared-budget/)

A four-room simulation study and controller-review application inspired by ZODPO. It asks what standard gradient-estimation alternatives buy when every plant transition counts.

The first frozen collection contains 1,280 runs: 64 seeds, four rollout horizons and five methods, each allowed 150,000 simulated plant transitions. At the registered 100-step horizon, two-point estimation with common noises improves the paired-cost statistic by about 2.48% over a previous-cost one-point baseline. The independent-noise two-point control is slightly better, so shared noise is not the improvement. Read [FINDINGS.md](FINDINGS.md) for the exact statistic, interval, all controls and limits.

This is one interpreted simulated plant, not a real-building test, new algorithm or author-code reproduction. Two-point estimation is already suggested in the original paper's future work. All endpoint controllers were stable in this collection; this does not establish safety, comfort constraints or actuator feasibility.

## Review the evidence

The application exposes every seed, horizon and method, paired comparisons, room temperatures, unbounded control inputs, learning checkpoints against actual plant transitions, scalar-message accounting and a local review-note export. The default case was fixed before outcome inspection. Demonstration traces start at 30°C and use separate simulated noises. Stationary cost is a known-model offline assessment, not a training signal.

- `PROTOCOL.md`, `COHORT.json`: prospective choices, primary comparison and random streams.
- `analysis/runs/`: all first learning outputs, with source receipts and actual first-rollout inputs.
- `analysis/assessment.json`, `analysis/summary.json`: every saved policy assessment and registered aggregate.
- `evaluation/`: all 1,280 saved demonstration traces and shared evaluation noises.
- `scripts/collect.cpp`: independent CPU simulation collector, no model-based policy guard.
- `scripts/check_outputs.py`, `scripts/check_assessment.py`, `scripts/check_evaluation.py`: separate NumPy reconstruction checks. The saved proofs state their scope.
- `site/`: 1,280 checksum-bound controller cases, charts and review application.

## Verify saved evidence and serve the site

Python 3.12 and NumPy 2.2.6 are sufficient for the publication checks. Node 22+ checks JavaScript syntax.

```
python -m pip install numpy==2.2.6
python scripts/check_saved.py
node --check site/app.mjs
python scripts/build_site.py
python -m http.server 8000 --directory _site
```

Open http://localhost:8000. CI verifies preserved files, projection and offline arithmetic. It does not retrain the controllers or establish physical safety.

## Fresh execution

Use a separate scratch git repository containing the protocol, cohort and scripts, without an existing `analysis/` directory. Compile with `clang++ -std=c++17 -O3 -Wall -Wextra scripts/collect.cpp -o collector`. Preserve the supplied first outputs elsewhere. The collector refuses to overwrite outputs and requires a clean committed implementation before collection. The authored fixtures and `COLLECTOR_FIXTURES_FINAL.json` must be present.

Run `python scripts/run_study.py`, then `python scripts/check_outputs.py`, `python scripts/analyze.py` and `python scripts/check_assessment.py`. For the fixed application demonstrations, run `python scripts/generate_evaluation.py` and `python scripts/check_evaluation.py` in the same fresh copy without an existing `evaluation/` directory. First failures must be retained. C++ normal distributions can differ across standard libraries; this is not a cross-platform bitwise-reproduction promise. The original compiler and binary/source hashes are preserved in `analysis/environment.json`.

The author-code link near a different paper on a coauthor's page was not treated as code for this study. Our implementation comes from the documented equations and explicit choices, including the paper's ambiguous nonadjacent resistance and inconsistent figure caption. The 2020 arXiv text read here differs in form from the later journal article. No source PDF is redistributed.

## Paper and attribution

Yingying Li, Yujie Tang, Runyu Zhang and Na Li, *Distributed Reinforcement Learning for Decentralized Linear Quadratic Control: A Derivative-Free Policy Optimization Approach*. Selected reading: [arXiv 1912.09135v3](https://arxiv.org/abs/1912.09135v3). Journal reference: IEEE Transactions on Automatic Control 67(12), 6429–6444 (2022), [DOI 10.1109/TAC.2021.3128592](https://doi.org/10.1109/TAC.2021.3128592).

Our code and authored simulated evidence are MIT licensed. There is no claim of endorsement. Public curation retains the original scientific bytes while excluding private intake/contact notes and the private UI brief; `PUBLIC_CURATION.json` records the exact source-inventory hashes and omissions. The public seal inventories explicitly cover only included files. Source PDFs, credentials and outreach drafts are not part of the repository.
