"""Suspension figures shared by the model export and the flight model (metres)."""
SETTLE = .105          # OMSI: bremse_level_setpoint, how far the body sits below its modelled height
STATIC = .12           # spring compression at maximum gross weight
RATIO = 1.5           # maximum travel divided by STATIC
EMPTY_KG, FUEL_KG, DRIVER_KG = 8301, 158, 77
GROSS_KG = 14440       # Alexander Dennis Enviro200 brochure, November 2026
LOAD = (EMPTY_KG + FUEL_KG + DRIVER_KG) / GROSS_KG
TRAVEL = STATIC * RATIO
EMPTY = STATIC * LOAD  # compression of the empty bus at rest
# wheel height relative to the modelled position when the spring is fully extended / fully compressed
WHEEL_EXTENDED = SETTLE - EMPTY
WHEEL_COMPRESSED = SETTLE - EMPTY + TRAVEL
