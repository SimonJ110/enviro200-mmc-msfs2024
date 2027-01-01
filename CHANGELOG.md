# Changelog

Changes to the Enviro200 MMC conversion for Microsoft Flight Simulator 2024. Newest first.
The bus model, textures and sounds are V3D's and are not part of this repository.

## 31 December 2026

First drivable, walkable version. Tested in MSFS 2024 except where noted.

### Added

**Driving**
- Suspension at the OMSI bus's ride height. The bus sinks as it is loaded.
- Passenger weight from the tablet's Cargo tab, in four equal areas, with the real gross weight. The drivetrain feels the load.
- Kneeling: hold the dash buttons to lower or raise the front by up to 80 mm. It needs the parking brake on, uses air, and levels itself when the brake is released.
- Wheelchair ramp, folded out and in by clicking it on foot. As on the real bus, the driver has to leave the cab to use it. Its angle follows the suspension, so the edge meets the road standing, kneeling or loaded, and the mouse wheel lifts it onto a kerb. While it is out the parking brake and doors are held.
- Stop bells: twelve pushes down the saloon and one at the wheelchair space, clicked on foot. Both Bus Stopping signs light, and the dash symbol flashes three times and stays on. Opening the doors resets everything.
- Two air tanks with working dials and a low air warning. The brakes, doors and kneeling use air.
- Three rear-facing views in place of mirrors, which MSFS 2024 does not support.

**Outside lights**
- Indicators, side repeaters, tail, brake, reversing and fog lamps throw real light, with strengths matched to the real bus.
- Main beam and headlight flash on the stalk.

**Cab**
- Light knob on the mouse wheel: off, side lights, dipped beam. Middle click pulls it out for the rear fog light.
- Hanover panel with keypad and live screen for choosing from 38 destinations (not fully confirmed).
- Cab door, opening window, and front and side sun blinds. The window and blinds can be set to any percentage.
- Indicator stalk on the mouse wheel, with its own movement and clicks.
- Horn in the middle of the steering wheel, and wipers with off, intermittent, slow, fast and wash.
- Cab light, lower saloon lights, hazards, indicators, parking brake lever, and a needle sweep and bulb check at switch-on.

**On foot**
- Walk on through the front doors, down the aisle to the back seats, and click the driver's seat to sit down.
- Solid floor, seats, panels and cab walls. The cab door blocks the way when open, and the front doors when shut.
- Emergency door buttons inside and outside.
- A driver's seat set-up of the bus's own. Flights start on foot outside the front doors, and Shift+C steps out there too. Middle clicking the cab door is meant to lead to the front platform, but see Known issues.

**Sounds**
- Engine note that follows revs, gears and load, plus the starter, Voith retarder, idle in gear, tyres, doors, indicators, reversing beeper, switches, air, kneeling, horn, wipers, washers, ramp and stop bells. Each is placed where it belongs on the bus.

**Tools**
- Automatic checks for the package, sounds, air system, kneeling, master switch, stalk, wipers, ramp, bells, front doors and driver's seat.

### Fixed
- The bus spawned in the air or fell through the ground.
- The steering wheel, dials and wipers turned about the wrong axis.
- Headlights and front indicators did not light, and the side lights made the whole bus glow.
- Indicators, doors and sounds drifted out of time at different frame rates.
- The master switch turned off only one of the three batteries.
- The air tanks could charge without the engine running.
- Clicks did nothing on foot: they have to be in the outside model, and MSFS's camera state still reports the cockpit while walking.
- The seat click covered everything else in the cab.
- The first driver's seat set-up crashed the sim as the bus loaded. The current one has a marker in the cab and a weight entry, and loads.
- The wiper speed wheel did nothing: two names differed only in capitals, which MSFS treats as the same.

### Known issues
- Middle clicking the cab door puts you at the front platform but down on the road, not on the floor. Use Shift+C to step out, which puts you outside the front doors.
- Copying files into the project while the sim is open makes MSFS reload the bus. This can put the avatar underground or leave old and new behaviour mixed together. End the flight, load another aircraft, then load the bus again (or restart the sim).
- The avatar needs about 1.1 m of space, so the solid part of each seat is set back from the aisle.

### Still to do
- Driver's screen, ticket machine and GSX passengers. See [TODO.md](TODO.md).

## 23 December 2026

### Added
- Tools to bring the OMSI 2 bus into Blender and export it for MSFS 2024.
- Drivetrain based on the bus's own figures: Cummins ISB 180 hp and Voith 4-speed.
- MSFS package builder, 38 destinations, first controls and package checks.
