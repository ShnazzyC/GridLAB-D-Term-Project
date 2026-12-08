# Four ZIP cases

Copy the four GLM files into your existing GridLAB-D-Term-Project root, next to IEEE_Node_4_Feeder.glm. Keep your original model.
Run commands from that project root so existing players/ and water_draw_profiles/ inputs resolve.

Cases (P/I/Z): CP 1/0/0; CI 0/1/0; CZ 0/0/1; MIX 0.3/0.3/0.4.
All three household loads use the same fractions and 0.95 lagging PF for every component.
The supplied network, 400 kVA transformer, clock, water heaters and input paths are retained.
Each case sets randomseed=12345 for repeatable defaults across runs.
Seven existing CSV recorders write to outputs/zip/<CASE>/.

```bash
mkdir -p outputs/zip/{CP,CI,CZ,MIX}
gridlabd ZIP_CP.glm
gridlabd ZIP_CI.glm
gridlabd ZIP_CZ.glm
gridlabd ZIP_MIX.glm
```

Run one command at a time and check errors before continuing. Rerunning a case overwrites its own CSV outputs.
These files have been checked for correct fractions and distinct output paths, but not simulated here: GridLAB-D and profile inputs were unavailable.
Your existing analyze_task2.py may read the original outputs/ folder; it must be adapted before analyzing these runs.
Compare transformer-input peak apparent power, minimum service voltage (voltage_12 / 240 V), and daily energy for the same measurement boundary in all four cases.
The provided service recorders contain power and line-to-line voltage, but no service current; add service current recording to complete that separate assignment requirement.
The 400 kVA configuration is retained for Task 2, not a final Task 3 transformer selection.
