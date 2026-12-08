import pandas as pd
from pathlib import Path

# Input and output directories
input_folder = Path("gld_project_datasets")
output_folder = Path("outputs")

for i in range(1, 4):

    # Read original household demand (kW)
    profile = pd.read_csv(
        input_folder / f"house_profile_{i}.csv"
    )

    # Read residential meter results
    meter = pd.read_csv(
        output_folder / f"house{i}_meter_results.csv",
        comment="#",
        header=None
    )

    # Read water heater results
    heater = pd.read_csv(
        output_folder / f"house{i}_waterheater_results.csv",
        comment="#",
        header=None
    )

    # Extract timestamps
    profile_time = pd.to_datetime(
        profile.iloc[:, 0].astype(str).str[:19]
    )
    meter_time = pd.to_datetime(meter[0].str[:19])
    heater_time = pd.to_datetime(heater[0].str[:19])

    # Verify timestamp alignment
    aligned = (
        profile_time.equals(meter_time)
        and meter_time.equals(heater_time)
    )

    if not aligned:
        print(f"House {i}: Timestamp mismatch")
        continue

    # Extract power values in kW
    household_power = profile.iloc[:, 1]
    meter_power = meter[1] / 1000
    heater_power = heater[3]

    # Calculate expected total demand
    expected_power = household_power + heater_power

    # Calculate absolute power error
    error = abs(meter_power - expected_power)

    print(f"\nHOUSE {i}")
    print(f"Samples: {len(meter)}")
    print(f"Timestamps aligned: {aligned}")
    print(f"Maximum error: {error.max():.6f} kW")
    print(f"Average error: {error.mean():.6f} kW")
    print(f"Peak heater power: {heater_power.max():.4f} kW")