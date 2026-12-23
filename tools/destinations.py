"""Selectable destinations, in the order the driver steps through them: (text, short code for the small route boxes)."""
import string
DESTINATIONS = (
    [("Not in Service", ""), ("Driver Training", "")]
    + [(f"Terminal {n}", f"T{n}") for n in range(1, 6)]
    + [(f"Terminal {c}", f"T{c}") for c in string.ascii_uppercase]
    + [(f"JetPark {n}", f"JP{n}") for n in range(1, 6)]
)
