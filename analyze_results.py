import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
# Folder containing GridLAB-D simulation output files
input_folder = Path("outputs")

# Create a folder to store the generated graphs and tables
output_folder = Path("results")
output_folder.mkdir(exist_ok=True)

# Store the energy consumption results for each house
summary = []

# Store the simulation data for plotting
meter_data = {}
waterheater_data = {}

# Process the simulation results for all three houses
for i in range(1, 4):

    # Read the household meter results
    meter = pd.read_csv(
        input_folder / f"house{i}_meter_results.csv",
        comment="#",
        header=None,
        names=["Time", "Real_Power", "Reactive_Power", "Voltage"]
    )

    # Read the water heater results
    heater = pd.read_csv(
        input_folder / f"house{i}_waterheater_results.csv",
        comment="#",
        header=None,
        names=[
            "Time",
            "Temperature",
            "Water_Demand",
            "Actual_Load",
            "Actual_Power",
            "Demand",
            "Heater_State"
        ]
    )

    # Convert timestamps into Python datetime values
    # Remove the PDT timezone label from the timestamps
    meter["Time"] = pd.to_datetime(meter["Time"].str[:19])
    heater["Time"] = pd.to_datetime(heater["Time"].str[:19])

    # Convert household real power from W to kW
    meter["Power_kW"] = meter["Real_Power"] / 1000

    # Extract voltage magnitude from polar notation
    meter["Voltage_Magnitude"] = (
        meter["Voltage"]
        .str.extract(r"^\+?(\d+\.?\d*)")[0]
        .astype(float)
    )

    # Check that consecutive samples are one minute apart
    for name, data in [("Meter", meter), ("Heater", heater)]:
        if not data["Time"].diff().dropna().eq(
            pd.Timedelta(minutes=1)
        ).all():
            raise ValueError(f"House {i}: {name} has irregular timestamps")

    # Calculate energy consumption in kWh
    # Each recorded sample represents one minute
    total_energy = meter["Power_kW"].sum() / 60
    heater_energy = heater["Actual_Load"].sum() / 60

    # Calculate the remaining household energy consumption
    remaining_energy = total_energy - heater_energy

    # Calculate the percentage consumed by the water heater
    heater_percentage = 100 * heater_energy / total_energy

    # Determine the maximum household power consumption
    peak_power = meter["Power_kW"].max()

    # Store the calculated results
    summary.append({
        "House": f"House {i}",
        "Total Energy (kWh)": total_energy,
        "Water Heater (kWh)": heater_energy,
        "Remaining Energy (kWh)": remaining_energy,
        "Heater Contribution (%)": heater_percentage,
        "Peak Power (kW)": peak_power
    })

    # Save the data for graphing
    meter_data[i] = meter
    waterheater_data[i] = heater


# ---------------- ENERGY SUMMARY ----------------

# Convert the results into an organized table
summary_table = pd.DataFrame(summary)

# Display the table in the terminal
print("\nDAILY ENERGY CONSUMPTION SUMMARY\n")
print(summary_table.round(2).to_string(index=False))

# Export the summary table to a CSV file
summary_table.round(2).to_csv(
    output_folder / "energy_summary.csv",
    index=False
)


# ---------------- HOUSEHOLD POWER ----------------

# Plot the total power consumption of each house
plt.figure(figsize=(12, 5))

for i in range(1, 4):
    plt.plot(
        meter_data[i]["Time"],
        meter_data[i]["Power_kW"],
        label=f"House {i}"
    )

plt.title("Household Power Consumption")
plt.xlabel("Time")
plt.ylabel("Real Power (kW)")
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()

# Save the graph as a high-resolution image
plt.savefig(
    output_folder / "household_power.png",
    dpi=300
)

plt.show()
plt.figure(figsize=(12, 5))

for i in range(1, 4):
    df = pd.read_csv(
        f"house{i}_waterheater_results.csv",
        comment="#",
        header=None
    )

    time = pd.to_datetime(
        df[0].str.slice(0, 19)
    )

    plt.plot(time, df[3], label=f"House {i}")

plt.title("Water Heater Power Consumption")
plt.xlabel("Time")
plt.ylabel("Power (kW)")
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig("water_heater_power.png", dpi=300)
plt.show()