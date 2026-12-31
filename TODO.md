# Queue

## Requested
- [ ] **Avatar:** everything on foot works (floor, seats, walls, cab door, sitting down). Still to do: stepping out of the cab onto the front platform.
  - Works: the bus's own seat loads without crashing. Flights start on foot outside the front doors. The cab door uses its own exit, which arrives at the right spot on the platform, but on the road, not on the floor.
  - The driver is on the road straight away, he does not fall (31 Dec 23:49).
  - Ruled out, each after a full restart: solid floors in the cab model as well, `projectOnGround = 0`, a point 32 cm and 5 cm above the floor. A point that moves is only read once, as the bus loads.
  - Not tried: whether an exit point's height does anything at all (put it very high once), one hollow shell in place of separate solid blocks, leaving the floor solids out of the outside model.
  - Until then: Shift+C from the cab goes outside the front doors.
- [x] **Kneeling:** confirmed in the sim. Front only, 80 mm, hold the buttons, parking brake on, levels when the brake comes off. Extra: the kneeling symbol on the driver display.

## Waiting for test results
- [x] Steering wheel, dials and needle sweep
- [ ] Ride height, moving suspension
- [x] Passenger weight loads from the tablet's Cargo tab and lowers the bus
- [ ] Even passenger areas (driver no longer gets a share), acceleration when loaded
- [x] Driver's view height (ChasePlane was overriding it)
- [x] Mirrors: MSFS has no working mirror feature (scrapped by Asobo). Replaced with three rear-facing mirror views; revisit if Asobo brings it back
- [x] Sounds: engine note follows gears and revs, reversing beeper correct for the real bus
- [x] Sound positions (engine and starter at the back), louder beeper, tyre noise, indicator and door timing
- [x] Air tank dials: fill with the engine running, drop with brakes and doors, low air warning
- [ ] Handling, gear changes, braking and turning circle
- [x] Side and rear indicators
- [x] Headlights and front indicators
- [x] Side lights no longer make the whole interior and body glow
- [x] Saloon lamps light the ceiling around them (seen in the sim)
- [ ] Cab and entrance lamps: same method, brightness to check
- [x] Tail, brake, reversing and fog lamps throw light
- [x] Stalk: wheel for the indicators, click to flash main beam, middle click to switch it on or off
- [ ] (Paused) Destination display more orange at night, if wanted
- [x] Headlight flare lines up with the glass
- [x] Indicators throw light (corners on the beacon and strobe circuits, side repeaters as ambient lights) and stand out beside the dipped beam
- [ ] Dipped beam: softer light of its own, instead of the aircraft landing light with its big glare
- [ ] Entrance and cab lights with doors open and side lights on
- [x] Light knob on the mouse wheel
- [x] Light knob middle click: pulls out for the rear fog light
- [x] Cab light switch
- [ ] Lower saloon switch works all saloon lights (upper switch is redundant)
- [ ] Parking brake lever
- [ ] Hanover panel: full keypad and live screen set the destination
- [x] Cab door and latch, cab window and both sun blinds, set to any percentage
- [x] On foot: emergency door buttons, cab door, and the driver's seat to sit down
- [x] Master switch turns everything off, and the compressor only fills the tanks with the engine running

## Later
- [ ] More sounds: turbo, brake squeal
- [x] Horn (middle of the steering wheel), wipers and washer (bottom of the windscreen)
- [x] Wheelchair ramp: click to fold out and in, on foot only, meets the road at any ride height
- [ ] Rain cleared from the windscreen by the wipers, and visible washer spray
- [ ] Driver's screen and ticket machine screen
- [x] Stop bells: pushes ring, signs and dash symbol light, opening the doors resets them
- [ ] Reversing camera
- [ ] Replace the borrowed spoiler and flap controls, if wanted
- [ ] **Later: GSX passengers.** Plan is to use GSX persistent (seated) passengers, with stairs flagged as ignored in GSX. Needs: a GSX aircraft profile using the front doors, the 49 seat positions taken from the model, and the passenger count matched to the EFB load. Unknown: whether GSX will seat people in an aircraft that isn't on its supported list.
