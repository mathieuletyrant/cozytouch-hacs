"""What is written per model id : sixteen corrections and six names.

`model.py` works out what a device is from what the API sends ; this is
what it puts back afterwards, for a model that is wrong about itself or
cannot say. Data, as `model_catalogue.py` and `model_product_ids.py` are.
See docs/decisions.md.
"""

from .air import OFF_HEAT, OFF_ONLY
from .infos import CozytouchDeviceType
from .tank import MANUAL_ECO_PROG

# What a model gets wrong about itself, or cannot say : the fields put back
# after everything the device declared, `None` removing one. Keyed by model
# id, each named as the vendor's catalogue names it. See docs/decisions.md.
_GAS_BOILER = {"HVACModes": OFF_HEAT, "type": CozytouchDeviceType.GAZ_BOILER}
_SPLIT_WATER_HEATER = {
    "HVACModes": OFF_HEAT,
    "HeatingModes": MANUAL_ECO_PROG,
    "type": CozytouchDeviceType.WATER_HEATER,
}
_NO_PROGRAM_TANK = {"HeatingModes": {0: "manual", 3: "eco_plus"}}

OVERRIDES: dict[int, dict] = {
    # A thermostat, where the derivation says otherwise.
    418: {  # LORIA 3 DUO R32
        "HVACModes": OFF_HEAT,
        "currentTemperatureAvailableZ1": True,
        "currentTemperatureAvailableZ2": False,
        "exhaustTemperatureAvailable": True,
        "overrideModeAvailable": True,
        "type": CozytouchDeviceType.THERMOSTAT,
    },
    # The catalogue calls the Naviclim box an air conditioner, and the app
    # agrees -- it is what makes a room behind it a clim. It drives one rather
    # than being one, so nothing of the room tables belongs on it.
    556: {  # Naviclim Hub
        "AirCirculationSpeeds": None,
        "HVACModes": OFF_ONLY,
        "ecoModeAvailable": None,
        "fanModes": None,
        "quietModeAvailable": None,
        "swingModes": None,
        "type": CozytouchDeviceType.HUB,
    },
    # Gas boilers : off and heat.
    227: _GAS_BOILER,  # Naema 2 30
    1444: _GAS_BOILER,  # NAEMA 3 MICRO 25
    1445: _GAS_BOILER,  # NAEMA 3 MICRO 30
    1446: _GAS_BOILER,  # NAEMA 3 MICRO 35
    1447: _GAS_BOILER,  # NAEMA 3 DUO 25
    1448: _GAS_BOILER,  # NAEMA 3 DUO 35
    # Thermodynamic water heaters : manual, eco and program.
    664: _SPLIT_WATER_HEATER,  # CALYPSO SPLIT VS 270L
    754: _SPLIT_WATER_HEATER,  # CALYPSO SPLIT VM 200L
    957: _SPLIT_WATER_HEATER,  # EGEO VS 200L
    1010: _SPLIT_WATER_HEATER,  # EGEO VS 250L
    # Tanks with no program : manual and eco+.
    1954: _NO_PROGRAM_TANK,  # LINEO CONNECTE MP 040L 2250W
    1955: _NO_PROGRAM_TANK,  # LINEO CONNECTE MP 065L 2250W
    1956: _NO_PROGRAM_TANK,  # LINEO CONNECTE MP 080L 2250W
    # see docs/decisions.md, *An absence only its own button starts*
    1957: {  # LINEO CONNECTE MP 100L 2250W
        **_NO_PROGRAM_TANK,
        "absenceStartsOnDevice": True,
    },
}

# The only names the vendor's catalogue does not carry. Everything else is
# named by it : the names this project used to spell itself were often less
# precise than the vendor's -- three Aeromax SPLIT 3 volumes shared one string
# where the catalogue names each. See docs/decisions.md.
MODEL_NAMES: dict[int, str] = {
    236: "Sauter Phazy",
    556: "Naviclim Hub",
    1353: "Calypso Split Interface",
    1376: "Domestic hot water",
    1391: "Generator",
    1763: "FLAT/S4 IOTHUB",
}
