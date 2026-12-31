# Queue

## Requested
- [ ] **Avatar:** everything on foot works (floor, seats, walls, cab door, sitting down). Still to do: step out onto the front platform without a seat helper of our own (that crashed the sim), passenger doors solid when shut.
- [ ] **Emergency door buttons:** make them work in avatar (walk-around) mode, so the doors can be opened from inside and outside on foot.
- [ ] **Driver's seat:** click the seat to enter or leave the cab, moving between driving and walking around on board.
- [ ] **Kneeling (built, to confirm in the sim):** front only, 80 mm, hold the buttons, parking brake on; extra weight over the front axle makes the bus sink on its springs. Still to do: the kneeling symbol on the driver display. Notes: the up/down bus button (`dashboard_button_22_a` up, `dashboard_button_22_b` down) lowers the bus for boarding. In OMSI it takes 5 s to go down, 2.5 s to rise, and cancels when the parking brake is released.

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
- [ ] (Paused) Cab, entrance and saloon lamps light the area around them: own light effects on recognition, wing and logo circuits, not yet seen in the sim
- [ ] (Paused) Destination display more orange at night, if wanted
- [x] Headlight flare lines up with the glass
- [ ] Front indicators amber, not yellow
- [ ] Entrance and cab lights with doors open and side lights on
- [x] Light knob on the mouse wheel
- [x] Light knob middle click: pulls out for the rear fog light
- [x] Cab light switch
- [ ] Lower saloon switch works all saloon lights (upper switch is redundant)
- [ ] Parking brake lever
- [ ] Hanover panel: full keypad and live screen set the destination
- [ ] Cab door handle, cab window and both sun blinds (mouse wheel)
- [ ] On foot: emergency door buttons, and the driver's seat to sit down or get up

## Later
- [ ] More sounds: horn, turbo, brake squeal, wipers, kneeling, ramp, stop bell
- [ ] Wiper and wheelchair ramp controls
- [ ] Driver's screen and ticket machine screen
- [ ] Next-stop bells, reversing camera
- [ ] Replace the borrowed spoiler and flap controls, if wanted
- [ ] **Later: GSX passengers.** Plan is to use GSX persistent (seated) passengers, with stairs flagged as ignored in GSX. Needs: a GSX aircraft profile using the front doors, the 49 seat positions taken from the model, and the passenger count matched to the EFB load. Unknown: whether GSX will seat people in an aircraft that isn't on its supported list.
