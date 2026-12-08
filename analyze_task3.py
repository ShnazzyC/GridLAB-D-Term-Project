from pathlib import Path

import subprocess
import pandas as pd
import numpy as np
import re
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.lines import Line2D

# Transformer ratings to investigate (kVA)
ratings = [15, 10]

# Four ZIP load cases from Task 2
zip_cases = ["CP", "CI", "CZ", "MIX"]

# Main Task 3 folder
task3_folder = Path("task3")
task3_folder.mkdir(exist_ok=True)

# Generate a GLM file for each rating and ZIP case
for rating in ratings:
    for case in zip_cases:

        # Read the original Task 2 model
        source_file = Path(f"ZIP_{case}.glm")
        model = source_file.read_text()

        # Change the distribution transformer rating
        model = model.replace(
            "power_rating 400;",
            f"power_rating {rating};"
        )

        model = model.replace(
            "powerC_rating 400;",
            f"powerC_rating {rating};"
        )

        # Create a separate output folder for each test
        output_folder = task3_folder / f"{rating}kVA" / case
        output_folder.mkdir(parents=True, exist_ok=True)

        # Redirect outputs to the Task 3 folder
        model = model.replace(
            f"outputs/zip/{case}/",
            f"task3/{rating}kVA/{case}/"
        )

        # Save the modified GLM file
        glm_file = task3_folder / f"ZIP_{case}_{rating}kVA.glm"
        glm_file.write_text(model)

        print(f"Created: {glm_file}")

print("\nTask 3 models generated successfully.")

# Run GridLAB-D simulations for each transformer and ZIP case
for rating in ratings:
    for case in zip_cases:

        # Locate the generated GLM file
        glm_file = task3_folder / f"ZIP_{case}_{rating}kVA.glm"

        print(f"\nRunning {rating} kVA - {case}")

        # Run the simulation and capture the terminal output
        result = subprocess.run(
            ["gridlabd", str(glm_file)],
            capture_output=True,
            text=True
        )

        # Save simulation logs for documentation
        log_file = task3_folder / f"{rating}kVA" / case / "simulation.log"

        log_file.write_text(
            result.stdout + "\n" + result.stderr
        )

        # Check whether the simulation completed successfully
        if result.returncode == 0:
            print("Simulation completed successfully.")
        else:
            print(f"Simulation failed. Check {log_file}")

print("\nAll Task 3 simulations attempted.")


# Convert GridLAB-D complex values into magnitudes
# Supports rectangular (j) and polar (d or r) formats
def magnitude(value):
    value = str(value).strip()

    if value.endswith(("d", "r")):
        return abs(float(re.match(
            r"^[+-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?",
            value
        ).group()))

    return abs(complex(value))


# Store the results for the transformer comparison table
summary = []

for rating in ratings:
    for case in zip_cases:

        folder = task3_folder / f"{rating}kVA" / case

        # Read transformer output data
        transformer = pd.read_csv(
            folder / "transformer_results.csv",
            comment="#",
            header=None
        )

        # Convert timestamps
        time = pd.to_datetime(
            transformer[0].str[:19]
        )

        # Verify full-day recording
        expected_time = pd.date_range(
            "2025-09-01",
            periods=1440,
            freq="min"
        )

        if not pd.DatetimeIndex(time).equals(expected_time):
            raise ValueError(
                f"Incomplete transformer data: {rating} kVA {case}"
            )

        # Calculate transformer input apparent power (kVA)
        apparent_power = transformer[1].apply(magnitude) / 1000

        # Calculate transformer loading (%)
        loading = apparent_power / rating * 100

        # Read service voltages for all three houses
        voltages = pd.DataFrame()

        for i in range(1, 4):

            meter = pd.read_csv(
                folder / f"house{i}_meter_results.csv",
                comment="#",
                header=None
            )

            meter_time = pd.to_datetime(
                meter[0].str[:19]
            )

            # Verify timestamp alignment
            if not meter_time.equals(time):
                raise ValueError(
                    f"Timestamp mismatch: {rating} kVA {case} House {i}"
                )

            # Convert line-to-line voltage to per unit
            voltages[f"House {i}"] = (
                meter[3].apply(magnitude) / 240
            )

        # Reject missing or invalid numerical results
        if not np.isfinite(apparent_power).all():
            raise ValueError("Invalid transformer power data")

        if not np.isfinite(voltages.to_numpy()).all():
            raise ValueError("Invalid service voltage data")

        # Calculate minimum and maximum service voltage
        min_voltage = voltages.min().min()
        max_voltage = voltages.max().max()

        # Each recorded sample represents one minute
        overload_duration = int((loading > 100).sum())

        # Identify loading and voltage violations
        violations = (
            (loading > 100)
            | (voltages < 0.95).any(axis=1)
            | (voltages > 1.05).any(axis=1)
        )

        # Find the first limiting condition
        if violations.any():
            first_index = violations[violations].index[0]
            first_violation = time.loc[first_index]

            reasons = []

            if loading.loc[first_index] > 100:
                reasons.append("Overload")

            if (voltages.loc[first_index] < 0.95).any():
                reasons.append("Undervoltage")

            if (voltages.loc[first_index] > 1.05).any():
                reasons.append("Overvoltage")

            limiting_condition = ", ".join(reasons)
            status = "FAIL"

        else:
            first_violation = "None"
            limiting_condition = "None"
            status = "PASS"

        # Store results
        summary.append({
            "Rating (kVA)": rating,
            "ZIP Case": case,
            "Peak Demand (kVA)": apparent_power.max(),
            "Peak Loading (%)": loading.max(),
            "Min Voltage (pu)": min_voltage,
            "Max Voltage (pu)": max_voltage,
            "Overload (min)": overload_duration,
            "First Violation": first_violation,
            "Limiting Condition": limiting_condition,
            "Status": status
        })


# Create the final comparison table
summary_table = pd.DataFrame(summary)

print("\nTRANSFORMER CANDIDATE COMPARISON\n")
print(summary_table.round(4).to_string(index=False))

# Save the comparison table
summary_table.round(4).to_csv(
    task3_folder / "transformer_comparison.csv",
    index=False
)

# --------------------------------------------------
# TASK 3: Generate transformer verification plots
# --------------------------------------------------

# Create a folder for Task 3 plots
plot_folder = task3_folder / "plots"
plot_folder.mkdir(exist_ok=True)

# Generate plots for each transformer rating
for rating in ratings:

    # ----------------------------------------------
    # Plot 1: Transformer loading
    # ----------------------------------------------

    plt.figure(figsize=(12, 5))

    for case in zip_cases:

        folder = task3_folder / f"{rating}kVA" / case

        # Read transformer results
        transformer = pd.read_csv(
            folder / "transformer_results.csv",
            comment="#",
            header=None
        )

        time = pd.to_datetime(transformer[0].str[:19])

        # Calculate apparent power and loading
        apparent_power = (
            transformer[1].apply(magnitude) / 1000
        )

        loading = apparent_power / rating * 100

        # Plot each ZIP case
        plt.plot(time, loading, label=case)

    # Maximum allowable transformer loading
    plt.axhline(
        100,
        color="red",
        linestyle="--",
        label="100% Loading Limit"
    )

    plt.title(f"{rating} kVA Transformer Loading")
    plt.xlabel("Time of Day")
    plt.ylabel("Transformer Loading (%)")

    plt.gca().xaxis.set_major_formatter(
        mdates.DateFormatter("%H:%M")
    )

    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    plt.savefig(
        plot_folder / f"loading_{rating}kVA.png",
        dpi=300
    )

    plt.close()

        # ----------------------------------------------
    # Plot 2: Residential service voltages
    # ----------------------------------------------

    fig, ax = plt.subplots(figsize=(12, 5))

    # Assign a distinct color to each ZIP case
    colors = {
        "CP": "tab:blue",
        "CI": "tab:orange",
        "CZ": "tab:green",
        "MIX": "tab:purple"
    }

    # Shade the acceptable voltage range
    ax.axhspan(
        0.95, 1.05,
        color="green",
        alpha=0.05
    )

    for case in zip_cases:

        folder = task3_folder / f"{rating}kVA" / case

        voltages = pd.DataFrame()

        # Read service voltages for all three houses
        for i in range(1, 4):

            meter = pd.read_csv(
                folder / f"house{i}_meter_results.csv",
                comment="#",
                header=None
            )

            time = pd.to_datetime(meter[0].str[:19])

            # Convert line-to-line voltage to per unit
            voltages[f"House {i}"] = (
                meter[3].apply(magnitude) / 240
            )

        # Calculate voltage limits across all houses
        min_voltage = voltages.min(axis=1)
        max_voltage = voltages.max(axis=1)

        # Minimum service voltage
        ax.plot(
            time,
            min_voltage,
            color=colors[case],
            linewidth=1.3,
            linestyle="-",
            alpha=0.85
        )

        # Maximum service voltage
        ax.plot(
            time,
            max_voltage,
            color=colors[case],
            linewidth=1.3,
            linestyle=":",
            alpha=0.85
        )

    # Upper and lower allowable voltage limits
    ax.axhline(0.95, color="black", linestyle="--")
    ax.axhline(1.05, color="black", linestyle="--")

    # Nominal service voltage
    ax.axhline(
        1.0,
        color="gray",
        linestyle="-.",
        linewidth=0.8
    )

    # Create a custom legend
    legend_items = [
        Line2D([0], [0], color=colors[case], label=case)
        for case in zip_cases
    ]

    legend_items.extend([
        Line2D([0], [0], color="gray",
               linestyle="-", label="Minimum Voltage"),
        Line2D([0], [0], color="gray",
               linestyle=":", label="Maximum Voltage"),
        Line2D([0], [0], color="black",
               linestyle="--", label="Voltage Limits")
    ])

    ax.legend(
        handles=legend_items,
        loc="upper center",
        ncol=4,
        fontsize=9
    )

    # Format the graph
    ax.set_title(
        f"{rating} kVA Transformer: Residential Service Voltages"
    )

    ax.set_xlabel("Time of Day")
    ax.set_ylabel("Service Voltage (pu)")
    ax.set_ylim(0.94, 1.06)

    ax.xaxis.set_major_formatter(
        mdates.DateFormatter("%H:%M")
    )

    ax.grid(True, alpha=0.2)

    plt.tight_layout()

    plt.savefig(
        plot_folder / f"voltage_{rating}kVA.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close()

print("\nTask 3 plots generated successfully.")
print(f"Plots saved to: {plot_folder}")