# Enviro200 MMC for MSFS 2024

Tools and code for a private, personal conversion of an OMSI 2 bus into a drivable vehicle for Microsoft Flight Simulator 2024.

**The bus itself is not in this repository.** The model, textures and sounds are V3D's copyright and may not be re-uploaded without V3D's permission. Files converted from them must stay out as well, and `.gitignore` blocks the common types. Do not make a converted bus public without permission.

## Status

| Part | State |
|---|---|
| Import into Blender with doors, wheels, steering, wipers and ramp | Done |
| MSFS materials, interior and exterior models, LODs | Done |
| Engine and gearbox code | Working in MSFS |
| MSFS package, flight model, contact points and cameras | Working in MSFS, still being tuned |
| Doors, lights, dials, rear views, 38 selectable destinations | Working in MSFS, still being tuned |
| Sounds: engine, retarder, road, doors, switches | Working in MSFS |
| Walking on board, solid seats and walls, clicks on foot | Working in MSFS |
| Air system, kneeling | Working in MSFS |
| Driver's screen, ticket machine | To do |

See [CHANGELOG.md](CHANGELOG.md) for what has changed and [TODO.md](TODO.md) for what is next.

## Contents

| File | Purpose |
|---|---|
| `src/BUS_Drivetrain.xml` | Cummins ISB 180hp and Voith 4-speed drivetrain |
| `tools/check_o3d.py` | Checks that the source models are unprotected |
| `tools/stage1_import.py` | OMSI files to a Blender scene |
| `tools/stage2_export.py` | Blender scene to MSFS 2024 models |
| `tools/stage3_package.py` | MSFS 2024 project, configs and behaviours |
| `tools/sounds.py` | Converts the recordings, writes sound.xml and the triggers |
| `tools/test_sounds.py` | Pretend drive and rev sweep for the sounds |
| `tools/destinations.py` | The list of destinations |
| `tools/check_package.py` | Checks the project's names, textures and scripts |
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
- `work/sdk_sample`: a copy of the SDK's `Samples\DevmodeProjects\SimObjects\Aircraft\SimpleAircraft`

Then run:

```
python tools/stage1_import.py
python tools/stage2_export.py
python tools/verify_models.py
python tools/stage3_package.py
python tools/check_package.py
python tools/test_drivetrain.py
```

Edit `tools/destinations.py`, then run stages 2 and 3 again, to change the destinations.

The finished project is `work/Enviro200MMC_Project`. Open `Enviro200MMC_Project.xml` in MSFS 2024's Developer Mode and build it.

The drivetrain test needs neither the bus nor the SDK.

## Credits

- Bus model, textures and original data: **V3D**. Original download: [ADL Enviro 200 MMC on Fellowsfilm](https://fellowsfilm.com/downloads/adl-enviro-200-mmc.1989/). See the guide in the original download for its full credits.
- The approach of driving a vehicle by adjusting its forward speed comes from **WombiiActual**'s fire truck. No code was copied from it.
- MSFS 2024 Blender plugin: Asobo Studio. Not included here.
