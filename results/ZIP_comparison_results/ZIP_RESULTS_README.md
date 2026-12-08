# Four ZIP case results

All 28 recorder files passed: 1,440 samples each, September 1, 2025 00:00–23:59 PDT, aligned at 60-second intervals, finite numeric values, identical water draws across cases. Input CSV files were supplied by the user; simulations ran on their Mac using Docker GridLAB-D 4.2.0-191209.

| Case | Peak transformer input (kVA) | Minimum service L–L (V) | Transformer input energy (kWh) |
|---|---:|---:|---:|
| CP | 10.558139 | 239.783 | 59.830535 |
| CI | 10.552605 | 239.783 | 59.839250 |
| CZ | 10.547169 | 239.783 | 59.846995 |
| MIX | 10.552080 | 239.783 | 59.839734 |

All peaks occur at 05:46 PDT. All recorded service line-to-line voltages range from 239.783 to 240.125 V, within 228–252 V (0.95–1.05 pu on 240 V). Equal extrema reflect recorder precision, not necessarily identical voltage trajectories.

The cases differ only slightly because the original 400 kVA transformer keeps voltage near nominal. CP is the highest peak; CZ is about 0.104% lower. At a given time, constant-current household real power scales with voltage magnitude and constant-impedance real power scales with its square; CP is voltage-independent. The mixed case uses 40% Z, 30% I, and 30% P. These rules apply to household triplex loads, not the explicit water-heater models. Slightly higher daily energy for CI/CZ is consistent with periods above nominal voltage; water-heater cycling can also respond to operating conditions. A smaller peak does not imply smaller daily energy.

Energy is estimated with a left-rectangle convention: each recorded minute represents the following 60 seconds, including 23:59–24:00. Apparent power is abs(transformer power_in), not the sum of separate household peaks. Complex polar quantities ending in d are parsed as magnitude and angle in degrees.

Transformer-input minus total service real power remains positive in every sample. Integrated losses within that boundary are approximately 0.00637–0.00638 kWh. This excludes the upstream feeder lines and substation transformer. See zip_comparison.csv for precise results; these checks do not independently verify every network parameter.

## Reproduce in your existing project

Copy analyze_zip_cases.py into the project root. Copy results/zip_comparison into your existing results folder to keep the already generated figures and tables. Keep the input data at outputs/zip/CP, CI, CZ, MIX.

Dependencies: numpy and matplotlib. Run:

```bash
python analyze_zip_cases.py
```

The script creates results/zip_comparison and overwrites its generated files on rerun. It does not edit GLM files or source CSVs. It produces zip_comparison.csv, house_summary.csv, zip_summary.png, zip_timeseries.png, and four power-balance plots.

## Remaining project work

This completes the four-case numerical comparison, not all of Task 2 or Task 3. The supplied model's service-meter recorders do not include service currents, which the assignment requires. Add those recorders and rerun for that requirement. Transformer currents are already recorded.

The retained 400 kVA transformer is a baseline, not a sizing recommendation. The maximum observed demand, 10.558139 kVA, is the initial sizing estimate. Use the provided candidate configurations, verify all four cases for each candidate, and test the next smaller candidate. The required candidate list/configurations were not supplied here.

Document simulator warnings: XFC400 connection does not support shunt impedance; unspecified water-heater height/diameter use defaults. The generated GLMs use a common random seed (12345). The study covers one day and cannot establish year-round adequacy.

Analysis and plotting assistance: OpenAI ChatGPT.
