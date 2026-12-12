"""What a hot-water tank offers, read off the mask the tank reports.

`supported_dhw_modes` (105011) lists what a tank can do, and the vendor app
builds its mode list from it. This is that reading, as `room.py` is a
room's. See docs/decisions.md.
"""

from .const import HEATING_MODE_ECO_PLUS, HEATING_MODE_MANUAL, HEATING_MODE_PROG
from .masks import DhwMode

# What a tank offers when it declares nothing. Shared, never mutated.
MANUAL_ECO_PROG = {
    0: HEATING_MODE_MANUAL,
    3: HEATING_MODE_ECO_PLUS,
    4: HEATING_MODE_PROG,
}


# The members of 105011 that are a mode, as (member, value written to 87,
# option). The other members are states, never written to 87 ; and the
# automatic mode is the option `eco_plus`. See docs/decisions.md.
DHW_MODE_MASKS = (
    (DhwMode.MANUAL, 0, "manual"),
    (DhwMode.ECO_COMFORT_SCHEDULE, 2, "eco_comfort_schedule"),
    (DhwMode.AUTO, 3, "eco_plus"),
    (DhwMode.PROG, 4, "prog"),
)


def declared_dhw_modes(
    modes: dict[int, str], declared: str | None, held: str | None = None
) -> dict[int, str]:
    """The hot-water modes 105011 declares, the model's table where it is absent.

    `held` is what 87 reads : a mode the tank is in is offered, declared or
    not. See docs/decisions.md.
    """
    offered = modes
    if declared is not None:
        mask = int(float(declared))
        offered = {
            value: option for bit, value, option in DHW_MODE_MASKS if bit & mask
        } or modes

    try:
        value = int(float(held or ""))
    except ValueError:
        return offered

    option = next((name for _, mode, name in DHW_MODE_MASKS if mode == value), None)
    if option is None or value in offered:
        return offered
    return dict(sorted({**offered, value: option}.items()))
