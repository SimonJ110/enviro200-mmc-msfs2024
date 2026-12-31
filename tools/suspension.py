"""Suspension figures shared by the model export and the flight model (metres)."""
SETTLE = .105          # OMSI: bremse_level_setpoint, how far the body sits below its modelled height
STATIC = .10           # spring compression at maximum gross weight
RATIO = 1.75           # maximum travel divided by STATIC
LOAD = .66             # empty weight as a share of maximum gross weight
TRAVEL = STATIC * RATIO
EMPTY = STATIC * LOAD  # compression of the empty bus at rest
# wheel height relative to the modelled position when the spring is fully extended / fully compressed
WHEEL_EXTENDED = SETTLE - EMPTY
WHEEL_COMPRESSED = SETTLE - EMPTY + TRAVEL
