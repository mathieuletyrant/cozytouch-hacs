"""Constants of the Magellan half : modes, presets, program blocks."""

# What `value_type` is on a row whose value is JSON, too long to be a state.
JSON_ARRAY = 4

SWING_MODE_UP = "up"
SWING_MODE_MIDDLE_UP = "middle_up"
SWING_MODE_MIDDLE_DOWN = "middle_down"
SWING_MODE_DOWN = "down"

HEATING_MODE_MANUAL = "manual"
HEATING_MODE_ECO_PLUS = "eco_plus"
HEATING_MODE_PROG = "prog"

AIR_CIRCULATION_SPEED_LOW = "low"
AIR_CIRCULATION_SPEED_MEDIUM = "medium"
AIR_CIRCULATION_SPEED_HIGH = "high"


# The three weekly programs these devices hold, by the first capability of
# each seven-day run. Read by the calendar, by the per-day sensors it disables
# and by the migration that disables them. A program has more than one
# candidate run because two firmware families store the same week in different
# places and no device reports both. See docs/decisions.md.
PROGRAM_BLOCKS = {
    "heating": (196, 100320),
    "cooling": (203, 100327),
    "hot_water": (237,),
}

# A block is seven consecutive capabilities, one per day, monday first, so an
# index into this tuple is an offset from the block's first id.
PROGRAM_DAYS = (
    "monday",
    "tuesday",
    "wednesday",
    "thursday",
    "friday",
    "saturday",
    "sunday",
)

# Writing is narrower than reading, deliberately : set_schedule refuses the
# hot-water block until a capture confirms it. See docs/decisions.md.
WRITABLE_PROGRAM_BLOCKS = {
    program: firsts
    for program, firsts in PROGRAM_BLOCKS.items()
    if program != "hot_water"
}


# When a tank may heat, three [start,end] ranges a day, 245 to 251. Apart from
# the blocks above : no setpoints, and a tank can report both. See
# docs/decisions.md, *A tank's time ranges are written*.
HOT_WATER_RANGES = "hot_water_ranges"
HOT_WATER_RANGES_FIRST = 245

# What the two schedule services take.
SERVICE_PROGRAMS = (*WRITABLE_PROGRAM_BLOCKS, HOT_WATER_RANGES)


def program_block(first: int) -> range:
    """The seven consecutive capability ids one weekly program is stored in."""
    return range(first, first + len(PROGRAM_DAYS))


def program_days(program: str) -> frozenset[int]:
    """Every id any firmware stores this program's days in."""
    return frozenset(
        capabilityId
        for first in PROGRAM_BLOCKS[program]
        for capabilityId in program_block(first)
    )


def stored_in(program: str, reports) -> int | None:
    """Where a device holds a program, all seven days of it or nowhere.

    `reports` answers whether one capability id is one the device sends. The
    runs are tried in order, since no device reports two of them. See
    docs/decisions.md.
    """
    for first in PROGRAM_BLOCKS[program]:
        if all(reports(day) for day in program_block(first)):
            return first

    return None


# A week of comfort periods in one capability, the Alfea's program. See
# docs/decisions.md, *issue #229*.
PERIOD_PROGRAMS = (
    # (program, zone, week, availability)
    ("heating", 1, 103, 176),
    ("cooling", 1, 104, 190),
    ("heating", 2, 101, 189),
    ("cooling", 2, 102, 191),
)


def period_programs(reports) -> list[tuple[str, int, int]]:
    """The period programs a device holds, as (program, zone, week).

    `reports` answers a capability id with its value, or None when the device
    does not send it.
    """
    return [
        (program, zone, week)
        for program, zone, week, availability in PERIOD_PROGRAMS
        if reports(week) is not None and str(reports(availability)) == "1"
    ]


SERVICE_VALUES = {
    "0": "off",
    "1": "auto",
    "3": "cool",
    "4": "heat",
    "5": "emergency_heat",
    "6": "pre_cooling",
    "7": "fan",
    "8": "dry",
    "9": "sleep",
}

# The value a service capability carries when a room is switched off, which
# is the one service value that is the room's own. See docs/decisions.md.
SERVICE_OFF = "0"

# The presets Home Assistant does not name : a room off its programme, on it,
# and on it with a setpoint of its own for a while.
PRESET_BASIC = "basic"
PRESET_PROG = "prog"
PRESET_OVERRIDE = "override"
PRESET_FROST = "frost_protection"
