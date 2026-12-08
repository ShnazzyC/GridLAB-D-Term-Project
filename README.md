# EE 430 - GridLAB-D Term Project

## Project Overview

This project models and analyzes three residential houses
connected to a shared distribution transformer using GridLAB-D.
The study evaluates household electrical demand, electric water
heating, ZIP load configurations, and transformer sizing over
a 24-hour simulation period.

## Software Requirements

- GridLAB-D version 5.3.0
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

Four ZIP load configurations were evaluated:

| Case | Impedance | Current | Power |
|------|-----------|---------|-------|
| CZ   | 100%      | 0%      | 0%    |
| CI   | 0%        | 100%    | 0%    |
| CP   | 0%        | 0%      | 100%  |
| MIX  | 40%       | 30%     | 30%   |

Run the four ZIP configurations using:

```bash
gridlabd ZIP_CP.glm
gridlabd ZIP_CI.glm
gridlabd ZIP_CZ.glm
gridlabd ZIP_MIX.glm
```

The results are used to compare electrical demand,
service voltages, and transformer loading.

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