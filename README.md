# EE 430 - GridLAB-D Term Project

## Project Overview

This project models and analyzes three residential houses
connected to a shared distribution transformer using GridLAB-D.
The study evaluates household electrical demand, electric water
heating, ZIP load configurations, and transformer sizing over
a 24-hour simulation period.

## Software Requirements

- GridLAB-D (Task 2 tested with version 4.2.0-191209 through Docker;
  version 5.3.0 reported for the local project setup)
- Docker Desktop, if using the Task 2 Docker commands
- Python 3
- NumPy
- Pandas
- Matplotlib

Install the required Python libraries using:

```bash
python3 -m pip install numpy pandas matplotlib
```

## Simulation Settings

- Solver: Newton-Raphson (NR)
- Simulation date: September 1, 2025
- Simulation duration: 24 hours
- Recording interval: 60 seconds
- Time zone: PST8PDT
- Residential service voltage: 120/240 V
- ZIP simulation random seed: 12345

## Task 1: Baseline Model

The baseline model consists of three residential houses
supplied by a shared 400 kVA distribution transformer.
Each house includes a household electrical load and an
electric water heater.

To prepare the household load profiles:

```bash
python3 prepare_profiles.py
```

To run the baseline simulation:

```bash
gridlabd IEEE_Node_4_Feeder.glm
```

To verify and analyze the simulation results:

```bash
python3 verify_model.py
python3 analyze_results.py
```

## Task 2: ZIP Load Analysis

Four household ZIP load configurations were evaluated.
All ZIP components used a 0.95 lagging power factor.

| Case | Impedance | Current | Power |
|------|-----------|---------|-------|
| CZ   | 100%      | 0%      | 0%    |
| CI   | 0%        | 100%    | 0%    |
| CP   | 0%        | 0%      | 100%  |
| MIX  | 40%       | 30%     | 30%   |

Run all commands from the project root. Prepare the input
profiles using the Task 1 instructions before running these
models. Household profiles, water draws, water-heater settings,
and random seed are held fixed across the four cases.

Create the output directories:

```bash
mkdir -p outputs/zip/{CP,CI,CZ,MIX}
```

With GridLAB-D installed locally:

```bash
for case in CP CI CZ MIX; do
  gridlabd "ZIP_${case}.glm" || break
done
```

Alternatively, the Task 2 simulations were run on an Apple
Silicon Mac using Docker Desktop and GridLAB-D 4.2.0-191209.
Start Docker Desktop, then run:

```bash
for case in CP CI CZ MIX; do
  docker run --rm --platform linux/amd64 \
    -v "$PWD:/model" -w /model \
    gridlabd/master:latest gridlabd "ZIP_${case}.glm" || break
done
```

The Docker tag `latest` can change. Check the installed
container version with:

```bash
docker run --rm --platform linux/amd64 \
  gridlabd/master:latest gridlabd --version
```

Each case writes seven CSV files to `outputs/zip/<case>/`:
three service-meter files, three water-heater files, and
one transformer file.

After all four simulations finish, run:

```bash
python3 analyze_zip_cases.py
```

The analysis script must be in the project root. It reads
`outputs/zip/` and writes comparison tables and plots to
`results/zip_comparison/`.

The script checks that all 28 CSV files contain 1,440 aligned,
finite one-minute samples and that water draws match across
cases. It compares peak transformer-input apparent power,
service voltages, daily energy, and the difference between
transformer-input power and combined service power.

Daily energy is calculated by applying each recorded power
sample over the following 60 seconds.

To generate the detailed constant-power figures and summary tables:

```bash
python3 analyze_task2.py
```

This script reads the constant-power results from
`outputs/zip/CP/` and saves figures and CSV summaries to
`results/task2/`.

The generated figures are:

- `transformer_vs_services.png`
- `service_voltages.png`
- `waterheater_behavior.png`
- `demand_components.png`

The summary tables include peak real-power demand, service
voltage limits, water-heater behavior, and daily energy by
demand component.

## Task 3: Transformer Selection and Verification

Two transformer ratings were evaluated under all four
ZIP configurations:

- 15 kVA
- 10 kVA

The verification criteria were:

- Transformer loading must not exceed 100%.
- Residential service voltages must remain between
  0.95 and 1.05 pu.

To reproduce the Task 3 analysis:

```bash
python3 analyze_task3.py
```

The simulation models, output data, comparison results,
and plots are located in the `task3/` directory.

## Final Results

| Transformer | Maximum Loading | Minimum Voltage | Result |
|-------------|-----------------|-----------------|--------|
| 15 kVA      | 70.57%          | 0.9839 pu       | PASS   |
| 10 kVA      | 105.98%         | 0.9754 pu       | FAIL   |

The 15 kVA transformer is recommended because it was the
smallest tested candidate that satisfied both loading
and voltage requirements under all four ZIP configurations.

The recommendation is based on the provided 24-hour
profiles and assumed transformer impedance parameters.

## Acknowledgments

ChatGPT was used to assist with code development,
debugging, data analysis, plotting, and report organization.
The project team reviewed the simulation results and
engineering conclusions.