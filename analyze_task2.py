from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
INPUT = ROOT / "outputs" / "zip" / "CP"
OUT = ROOT / "results" / "task2"
OUT.mkdir(parents=True, exist_ok=True)


def read_results(filename):
    df = pd.read_csv(INPUT / filename, comment="#", header=None)
    df.index = pd.to_datetime(df.pop(0).str.slice(0, 19))

    if df.index.has_duplicates:
        raise ValueError(f"Duplicate timestamps in {filename}")

    if len(df) != 1440 or not (
        df.index.to_series().diff().dropna()
        == pd.Timedelta(minutes=1)
    ).all():
        raise ValueError(f"{filename}: expected 1,440 one-minute samples")

    return df


transformer = read_results("transformer_results.csv")

# This file stores transformer power_in as rectangular complex power.
transformer_kw = transformer[1].map(
    lambda value: complex(str(value).strip()).real / 1000
)

house_powers = []
for i in range(1, 4):
    meter = read_results(f"house{i}_meter_results.csv")

    if not meter.index.equals(transformer.index):
        raise ValueError(f"House {i}: timestamps do not match transformer")

    house_powers.append(pd.to_numeric(meter[1], errors="raise") / 1000)

comparison = pd.DataFrame({
    "Transformer input (kW)": transformer_kw,
    "Combined services (kW)": sum(house_powers),
})

if comparison.isna().any().any():
    raise ValueError("Missing power data")

comparison["Difference (W)"] = (
    comparison["Transformer input (kW)"]
    - comparison["Combined services (kW)"]
) * 1000

# Each sample represents the following one-minute interval.
input_energy = comparison["Transformer input (kW)"].sum() / 60
service_energy = comparison["Combined services (kW)"].sum() / 60

print(f"Transformer input energy: {input_energy:.4f} kWh")
print(f"Combined service energy: {service_energy:.4f} kWh")
print(f"Energy difference: {input_energy - service_energy:.4f} kWh")
print(
    "Power difference range: "
    f"{comparison['Difference (W)'].min():.3f} to "
    f"{comparison['Difference (W)'].max():.3f} W"
)

fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True)

axes[0].plot(
    comparison.index, comparison["Transformer input (kW)"],
    label="Transformer input", linewidth=2
)
axes[0].plot(
    comparison.index, comparison["Combined services (kW)"],
    label="Sum of three service meters", linestyle="--"
)
axes[0].set_ylabel("Real power (kW)")
axes[0].set_title("Existing constant-power case: transformer and services")
axes[0].legend()

axes[1].plot(comparison.index, comparison["Difference (W)"])
axes[1].set_ylabel("Power difference (W)")
axes[1].set_xlabel("Simulation time")

for ax in axes:
    ax.grid(True, alpha=0.3)

fig.autofmt_xdate()
fig.tight_layout()
fig.savefig(OUT / "transformer_vs_services.png", dpi=300)
comparison.to_csv(OUT / "power_balance.csv", index_label="Time")
plt.close(fig)

print(f"Saved plot and comparison data to: {OUT}")

# ---------------- PEAK DEMAND COMPARISON ----------------

peak_rows = []

for i, power in enumerate(house_powers, start=1):
    peak_rows.append({
        "Measurement": f"House {i} service",
        "Peak real power (kW)": power.max(),
        "Time of peak": power.idxmax().strftime("%H:%M"),
    })

combined_kw = comparison["Combined services (kW)"]

for name, power in [
    ("Combined services", combined_kw),
    ("Transformer input", transformer_kw),
]:
    peak_rows.append({
        "Measurement": name,
        "Peak real power (kW)": power.max(),
        "Time of peak": power.idxmax().strftime("%H:%M"),
    })

peak_table = pd.DataFrame(peak_rows)

print("\nPEAK REAL-POWER DEMAND — CONSTANT-POWER CASE")
print(peak_table.round(4).to_string(index=False))

peak_table.to_csv(OUT / "peak_demand_summary.csv", index=False)

# Individual house peaks may occur at different times.
sum_individual_peaks = sum(power.max() for power in house_powers)

print(f"\nSum of individual house peaks: {sum_individual_peaks:.4f} kW")
print(f"Actual combined service peak: {combined_kw.max():.4f} kW")

# Apparent power includes both real and reactive power.
transformer_kva = transformer[1].map(
    lambda value: abs(complex(str(value).strip())) / 1000
)

print(
    f"Transformer peak apparent power: {transformer_kva.max():.4f} kVA"
    f" at {transformer_kva.idxmax():%H:%M}"
)

# ---------------- SERVICE VOLTAGES ----------------

def voltage_magnitude(value):
    text = str(value).strip()

    # GridLAB-D polar format: magnitude+angle d (or r).
    if text.endswith(("d", "r")):
        import re
        match = re.fullmatch(
            r"([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)"
            r"([+-](?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)[dr]",
            text,
        )
        if match is None:
            raise ValueError(f"Unrecognized voltage: {text}")
        return abs(float(match.group(1)))

    # Rectangular format: real+imaginary j.
    return abs(complex(text))


voltage_rows = []
voltage_data = pd.DataFrame(index=transformer.index)

for i in range(1, 4):
    meter = read_results(f"house{i}_meter_results.csv")

    if not meter.index.equals(transformer.index):
        raise ValueError(f"House {i}: voltage timestamps do not match")

    volts = meter[3].map(voltage_magnitude)
    pu = volts / 240.0

    voltage_data[f"House {i} (pu)"] = pu
    voltage_rows.append({
        "Service": f"House {i}",
        "Minimum (V)": volts.min(),
        "Maximum (V)": volts.max(),
        "Minimum (pu)": pu.min(),
        "Maximum (pu)": pu.max(),
        "Time of minimum": pu.idxmin().strftime("%H:%M"),
        "Within 0.95–1.05 pu": bool(pu.between(0.95, 1.05).all()),
    })

voltage_table = pd.DataFrame(voltage_rows)

print("\nLINE-TO-LINE SERVICE VOLTAGES — 240 V BASE")
print(voltage_table.round(5).to_string(index=False))

voltage_table.to_csv(OUT / "voltage_summary.csv", index=False)
voltage_data.to_csv(OUT / "service_voltages.csv", index_label="Time")

fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True)

for column in voltage_data:
    for ax in axes:
        ax.plot(voltage_data.index, voltage_data[column], label=column)

axes[0].axhline(0.95, color="red", linestyle="--", label="Voltage limits")
axes[0].axhline(1.05, color="red", linestyle="--")
axes[0].set_ylim(0.94, 1.06)
axes[0].set_title("Constant-power case: line-to-line service voltages")
axes[0].legend()

axes[1].set_title("Expanded view of voltage variation")
axes[1].set_xlabel("Simulation time")

for ax in axes:
    ax.set_ylabel("Voltage (pu, 240 V base)")
    ax.grid(True, alpha=0.3)

fig.autofmt_xdate()
fig.tight_layout()
fig.savefig(OUT / "service_voltages.png", dpi=300)
plt.close(fig)

print("Saved voltage summary and service_voltages.png")

# ---------------- WATER-HEATER BEHAVIOR ----------------

heater_summary = []

fig, axes = plt.subplots(
    3, 3, figsize=(15, 9), sharex=True, sharey="row"
)

for i in range(1, 4):
    heater = read_results(f"house{i}_waterheater_results.csv")

    if not heater.index.equals(transformer.index):
        raise ValueError(f"House {i}: heater timestamps do not match")

    temperature = pd.to_numeric(heater[1], errors="raise")
    water_draw = pd.to_numeric(heater[2], errors="raise")
    power_kw = pd.to_numeric(heater[3], errors="raise")

    if pd.concat(
        [temperature, water_draw, power_kw], axis=1
    ).isna().any().any():
        raise ValueError(f"House {i}: missing water-heater data")

    col = i - 1

    axes[0, col].step(
        heater.index, water_draw, where="post", color="tab:blue"
    )
    axes[0, col].set_title(f"House {i}")

    axes[1, col].plot(
        heater.index, temperature, color="tab:orange"
    )
    axes[1, col].axhline(
        120, color="gray", linestyle="--", label="120°F setpoint"
    )

    axes[2, col].step(
        heater.index, power_kw, where="post", color="tab:red"
    )

    heater_summary.append({
        "Heater": f"House {i}",
        "Water draw (gal)": water_draw.sum(),
        "Minimum temperature (F)": temperature.min(),
        "Maximum temperature (F)": temperature.max(),
        "Peak power (kW)": power_kw.max(),
        "Energy (kWh)": power_kw.sum() / 60,
    })

axes[0, 0].set_ylabel("Water draw (gpm)")
axes[1, 0].set_ylabel("Tank temperature (°F)")
axes[2, 0].set_ylabel("Electrical real power (kW)")
axes[1, 0].legend(fontsize=8)

from matplotlib.dates import DateFormatter, HourLocator

for ax in axes.flat:
    ax.grid(True, alpha=0.3)

for ax in axes[2, :]:
    ax.set_xlabel("Simulation time")
    ax.xaxis.set_major_locator(HourLocator(interval=6))
    ax.xaxis.set_major_formatter(DateFormatter("%H:%M"))

fig.suptitle("Water-heater behavior — constant-power household-load case")
fig.tight_layout(rect=[0, 0, 1, 0.96])
fig.savefig(OUT / "waterheater_behavior.png", dpi=300)
plt.close(fig)

heater_table = pd.DataFrame(heater_summary)
heater_table.to_csv(OUT / "waterheater_summary.csv", index=False)

print("\nWATER-HEATER SUMMARY")
print(heater_table.round(3).to_string(index=False))
print("Saved waterheater_behavior.png and waterheater_summary.csv")

# ---------------- DEMAND COMPONENTS ----------------

fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
component_summary = []

for i in range(1, 4):
    meter = read_results(f"house{i}_meter_results.csv")
    heater = read_results(f"house{i}_waterheater_results.csv")

    if not meter.index.equals(heater.index):
        raise ValueError(f"House {i}: meter and heater times differ")

    service_kw = pd.to_numeric(meter[1], errors="raise") / 1000
    heater_kw = pd.to_numeric(heater[3], errors="raise")
    household_kw = service_kw - heater_kw

    components = pd.DataFrame({
        "Household estimated (kW)": household_kw,
        "Water heater (kW)": heater_kw,
        "Combined service (kW)": service_kw,
    })

    if components.isna().any().any():
        raise ValueError(f"House {i}: missing demand data")

    components.to_csv(
        OUT / f"house{i}_demand_components.csv",
        index_label="Time",
    )

    ax = axes[i - 1]
    ax.plot(
        components.index, household_kw,
        label="Household excluding heater (estimated)",
        color="tab:blue",
    )
    ax.plot(
        components.index, heater_kw,
        label="Water heater", color="tab:orange",
    )
    ax.plot(
        components.index, service_kw,
        label="Combined service", color="black",
        linestyle="--", linewidth=1.2,
    )

    ax.set_title(f"House {i}")
    ax.set_ylabel("Real power (kW)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8, loc="upper right")

    component_summary.append({
        "House": f"House {i}",
        "Household estimated (kWh)": household_kw.sum() / 60,
        "Water heater (kWh)": heater_kw.sum() / 60,
        "Combined service (kWh)": service_kw.sum() / 60,
    })

axes[-1].set_xlabel("Simulation time")
axes[-1].xaxis.set_major_locator(HourLocator(interval=3))
axes[-1].xaxis.set_major_formatter(DateFormatter("%H:%M"))

fig.suptitle("Demand components — constant-power household-load case")
fig.tight_layout(rect=[0, 0, 1, 0.96])
fig.savefig(OUT / "demand_components.png", dpi=300)
plt.close(fig)

component_table = pd.DataFrame(component_summary)
component_table.to_csv(OUT / "demand_components_summary.csv", index=False)

print("\nDAILY ENERGY BY DEMAND COMPONENT")
print(component_table.round(3).to_string(index=False))
print("Saved demand_components.png and component CSV files")