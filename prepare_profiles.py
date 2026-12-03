import csv
from pathlib import Path

# Input and output folders
input_folder = Path("gld_project_datasets")
output_folder = Path("players")

output_folder.mkdir(exist_ok=True)

# Convert household real power (kW) to apparent
# base power (VA) using a 0.95 lagging power factor.
# and remove the CSV headers.

for i in range(1, 4):

    input_file = input_folder / f"house_profile_{i}.csv"
    output_file = output_folder / f"house_{i}_power.player"

    with open(input_file, "r") as source:
        with open(output_file, "w") as destination:

            reader = csv.reader(source)
            next(reader)

            for row in reader:
                timestamp = row[0]
                power_kw = float(row[1])
                power_w = (power_kw * 1000)/0.95

                destination.write(
                    f"{timestamp},{power_va:.6f}\n"
                )

    print(f"Created {output_file}")