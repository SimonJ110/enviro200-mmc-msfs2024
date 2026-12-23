# Enviro200 MMC for MSFS 2024

Tools and code for a private, personal conversion of an OMSI 2 bus into a drivable vehicle for Microsoft Flight Simulator 2024.

**The bus itself is not in this repository.** The model, textures and sounds are V3D's copyright and may not be re-uploaded without V3D's permission. Files converted from them must stay out as well, and `.gitignore` blocks the common types. Do not make a converted bus public without permission.

## Status

| Part | State |
|---|---|
| Import into Blender with doors, wheels, steering, wipers and ramp | Done |
| MSFS materials, interior and exterior models, LODs | Done |
| Engine and gearbox code | Tested in a simulation, not yet in MSFS |
| MSFS package, flight model, contact points and cameras | To do |
| Door and light switches, dashboard needles, live mirrors | To do |
| Driver's screen, ticket machine, sounds | To do |

## Contents

| File | Purpose |
|---|---|
| `src/BUS_Drivetrain.xml` | Cummins ISB 180hp and Voith 4-speed drivetrain |
| `tools/check_o3d.py` | Checks that the source models are unprotected |
| `tools/stage1_import.py` | OMSI files to a Blender scene |
| `tools/stage2_export.py` | Blender scene to MSFS 2024 models |
| `tools/verify_models.py` | Reloads and renders the exported models |
| `tools/test_drivetrain.py` | Simulated road test of the drivetrain |
| `tools/paths.py` | Folder locations |

## Running it

Needs Python 3.13. `bpy` is pinned to 5.2 LTS because the MSFS plugin supports it.

```
pip install bpy==5.2.6 pillow
```

Create a `work` folder (git ignores it) containing:

- `work/omsi`: the extracted bus archive, so that `work/omsi/Vehicles` exists
- `work/sdk_blender`: a copy of `MSFS 2024 SDK\Tools\Blender`

Then run:

```
python tools/stage1_import.py
python tools/stage2_export.py
python tools/verify_models.py
python tools/test_drivetrain.py
```

Set `BUS_FRONT`, `BUS_NUMBER` and `BUS_SIDE` before stage 2 to change the destination display.

The drivetrain test needs neither the bus nor the SDK.

## Credits

- Bus model, textures and original data: **V3D**. Original download: [ADL Enviro 200 MMC on Fellowsfilm](https://fellowsfilm.com/downloads/adl-enviro-200-mmc.1989/). See the guide in the original download for its full credits.
- The approach of driving a vehicle by adjusting its forward speed comes from **WombiiActual**'s fire truck. No code was copied from it.
- MSFS 2024 Blender plugin: Asobo Studio. Not included here.
