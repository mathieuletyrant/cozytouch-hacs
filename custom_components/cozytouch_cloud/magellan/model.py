"""What a device is : its type, its modes, its flags and its name.

Read from the top, in the order `get_model_infos` applies it :

1. a zone of a ducted heat pump is recognised by its name ;
2. `derive` types the device from its `productId`, the `productId` of the
   interface it hangs off, and `modelFamily` where Atlantic assigns none ;
   `name_of` names it ;
3. `apply_capabilities` lets what the device reports narrow that, each kind
   of reading in its module (`room.py`, `air.py`) ;
4. `OVERRIDES` puts back what a model gets wrong about itself ;
5. `MODEL_NAMES` renames the six the catalogue does not carry.

The fields are `ModelInfos`'s, in `infos.py`, with what each reads as when
absent ; the two tables of 4 and 5 are data, in `model_overrides.py`. See
docs/decisions.md.
"""

from dataclasses import dataclass, field

from homeassistant.components.climate.const import (
    FAN_AUTO,
    FAN_HIGH,
    FAN_LOW,
    FAN_MEDIUM,
)

from .air import AC_HVAC_MODES, CIRCUIT_HVAC_MODES, OFF_HEAT, OFF_ONLY, apply_air
from .const import (
    AIR_CIRCULATION_SPEED_HIGH,
    AIR_CIRCULATION_SPEED_LOW,
    AIR_CIRCULATION_SPEED_MEDIUM,
    SWING_MODE_DOWN,
    SWING_MODE_MIDDLE_DOWN,
    SWING_MODE_MIDDLE_UP,
    SWING_MODE_UP,
)
from .infos import CozytouchDeviceType, ModelInfos
from .model_catalogue import MODEL_CATALOGUE
from .model_overrides import MODEL_NAMES, OVERRIDES
from .model_product_ids import PRODUCT_IDS
from .room import apply_room
from .tank import MANUAL_ECO_PROG, apply_tank

# What the API calls a zone of a ducted heat pump. The name is the signal
# rather than the model id, and it is the API's `name` and not `customName`
# -- see docs/decisions.md.
ZONE_NAME_PREFIX = "THZONE"


# The entry points.


def get_device_model_infos(
    devices: list[dict], dev: dict, zoneName: str | None = None
) -> ModelInfos:
    """The table's answer for one device, given every device on its account.

    The entry point every caller uses, because three of the inputs are
    properties of the account rather than of the device : the name a zone is
    recognised by, the interface a room hangs off -- which is what says whether
    a room is a radiator or an air conditioner -- and what the API calls the
    device.
    """
    masterDeviceId = dev.get("masterDeviceId")
    master = next(
        (found for found in devices if found["deviceId"] == masterDeviceId), None
    )

    return get_model_infos(
        dev["modelId"],
        zoneName,
        dev.get("name"),
        master["modelId"] if master else None,
        productId=dev.get("productId"),
        modelFamily=dev.get("modelFamily"),
        masterProductId=master.get("productId") if master else None,
        masterFamily=master.get("modelFamily") if master else None,
        capabilities={
            int(found["capabilityId"]): found["value"]
            for found in dev.get("capabilities") or ()
        },
        # What the API calls the device, for hardware the catalogue does not
        # name. "---" is what it sends for a zone rather than leaving the
        # field out, so it is read as nothing. See docs/decisions.md.
        fallbackName=next(
            (
                found
                for found in (dev.get("longName"), dev.get("customName"))
                if found and found != "---"
            ),
            None,
        ),
    )


def get_model_infos(
    modelId: int,
    zoneName: str | None = None,
    deviceName: str | None = None,
    masterModelId: int | None = None,
    *,
    productId: int | None = None,
    modelFamily: str | None = None,
    masterProductId: int | None = None,
    masterFamily: str | None = None,
    fallbackName: str | None = None,
    capabilities: dict[int, str] | None = None,
) -> ModelInfos:
    """What this integration knows about one device.

    The device answers first and the overrides correct it, which is the way
    round the vendor's own client works. `productId` comes from the device
    where there is one and from the catalogue otherwise, so an id with no
    device beside it -- a dump, a repair, a test -- still resolves.
    """
    modelInfos = ModelInfos(modelId=modelId, HVACModesCapabilityId={7, 8})

    if deviceName is not None and deviceName.startswith(ZONE_NAME_PREFIX):
        # A zone of a ducted heat pump, recognised by its name because the
        # model id it arrives under is its parent's. See docs/decisions.md.
        modelInfos.name = f"Zone ({zoneName})" if zoneName else deviceName
        modelInfos.type = CozytouchDeviceType.ZONE
        # Empty on purpose : off/heat made a zone read as a thermostat.
        modelInfos.HVACModes = {}
        return modelInfos

    # 0 is what the vendor leaves on a model it assigns no product type, so it
    # is read as nothing and the catalogue answers instead.
    if not productId:
        productId = PRODUCT_IDS.get(modelId)
    if not masterProductId and masterModelId is not None:
        masterProductId = PRODUCT_IDS.get(masterModelId)

    # The interface a room hangs off, by its productId where it has one and by
    # the family it declares where the vendor assigns none.
    masterKind = product_type(masterProductId) or masterFamily

    derive(modelInfos, productId, modelFamily, masterKind, zoneName, fallbackName)

    # What the device reports outranks what any table guessed for its model,
    # which is the whole direction of this. A caller with no device beside the
    # id passes nothing and keeps the table's answer.
    if capabilities is not None:
        apply_capabilities(modelInfos, capabilities)

    # What the device gets wrong about itself, and what it cannot say. Every
    # entry was measured against the branch it replaced ; `None` removes a
    # field the derivation set. See docs/decisions.md.
    for key, value in OVERRIDES.get(modelId, {}).items():
        if value is None:
            modelInfos.pop(key, None)
        else:
            setattr(modelInfos, key, value)

    # Names this project spells differently from the vendor's catalogue.
    # Renaming one renames somebody's device, which is why they are kept.
    if modelId in MODEL_NAMES:
        modelInfos.name = MODEL_NAMES[modelId]

    return modelInfos


# 2. What the API's own classification says.

# The flags a derived device needs beyond its type. A gateway fronting an air
# conditioning installation reports the away mode itself -- capability 152 sits
# on it and on nothing else -- but has no absence *setpoint*, which is what the
# mapped gateway branches say too. Left off means `capability.py` takes the
# flag as held, so a gateway missing from here grows a setpoint it cannot
# drive. See docs/decisions.md.
# A room inherits these from its gateway, so the eco suppression the mapped
# rooms carry reaches a derived one too. On the gateway itself it says the same
# thing and costs nothing : a box reports neither capability.
_AC_GATEWAY = {"awayModeTemperatureAvailable": False}

# Everything a room air conditioner carries beyond its type and its modes.
_AC_ROOM = {
    **_AC_GATEWAY,
    "ecoModeAvailable": False,
    "quietModeAvailable": True,
    "AirCirculationSpeeds": {
        1: AIR_CIRCULATION_SPEED_LOW,
        2: AIR_CIRCULATION_SPEED_MEDIUM,
        3: AIR_CIRCULATION_SPEED_HIGH,
    },
    "fanModes": {1: FAN_LOW, 2: FAN_MEDIUM, 3: FAN_HIGH, 5: FAN_AUTO},
    "swingModes": {
        1: SWING_MODE_UP,
        2: SWING_MODE_MIDDLE_UP,
        3: SWING_MODE_MIDDLE_DOWN,
        4: SWING_MODE_DOWN,
    },
}

# A water heater's modes, which every one of them reads the same way.
_PROG = {"HeatingModes": MANUAL_ECO_PROG}

# The half of an appliance that reports readings and drives nothing : it has no
# mode capability at all, where everything else answers on 7 or 8.
_NO_CLIMATE = {"HVACModesCapabilityId": set()}


@dataclass(frozen=True)
class Product:
    """One of the vendor's product types, and what a device of it is here.

    `type` is None where the product decides nothing : a room is typed by
    the interface it hangs off, anything else by the family it declares. `slot` is
    for a device named after its position : the word it is called by and the
    productId its numbering counts from. `winks` and `zones_wink` are the
    identify button, on the product itself and on a zone behind it.
    """

    ids: frozenset[int]
    type: CozytouchDeviceType | None = None
    modes: dict = field(default_factory=dict)
    flags: dict = field(default_factory=dict)
    slot: tuple[str, int] | None = None
    winks: bool = False
    zones_wink: bool = False


_T = CozytouchDeviceType

# What Atlantic's own app classifies on, one row per product type : the ids
# are the ranges of `ProductType.java` in the decompiled client, which the
# setup view's `productId` indexes ; the rest is what this project makes of
# it. The identify button is not a capability the device reports :
# `GacomaDeviceFactory` picks a class from the pair (own productId,
# parent's) and each class carries the answer as a constant. See
# docs/decisions.md.
PRODUCTS: dict[str, Product] = {
    # A room is typed by the interface it hangs off : see ROOM_BEHIND.
    "ROOM": Product(frozenset((*range(26, 31), *range(97, 112)))),
    "AIR_CONDITIONER_UI": Product(
        frozenset(range(31, 41)),
        _T.AC_CONTROLLER,
        OFF_ONLY,
        slot=("Air Conditioner User Interface", 30),
        winks=True,
    ),
    "TH_ZONE": Product(frozenset(range(65, 95)), _T.ZONE),
    "CESA_V2_MAIN_COMPONENT": Product(
        frozenset({54}), _T.HEAT_PUMP, flags=_NO_CLIMATE
    ),
    "CESA_V2_GENERATOR": Product(
        frozenset(range(58, 62)), _T.HEAT_PUMP, flags=_NO_CLIMATE
    ),
    "DHW": Product(frozenset({47, 62}), _T.WATER_HEATER, OFF_HEAT, _PROG),
    "AIR_CONDITIONER": Product(frozenset({25}), _T.AC, AC_HVAC_MODES, _AC_ROOM),
    "NAVI_HUB": Product(
        frozenset({63}), _T.HUB, OFF_ONLY, _AC_GATEWAY, zones_wink=True
    ),
    "ZONI_CLIM_HUB": Product(
        frozenset({96}), _T.HUB, OFF_ONLY, _AC_GATEWAY, zones_wink=True
    ),
    "SPLIT_3S_HUB": Product(
        frozenset({95}), _T.HUB, OFF_ONLY, _AC_GATEWAY, zones_wink=True
    ),
    "DISCOVER_MASTER": Product(frozenset({6, 44, 112, 113}), _T.HUB, OFF_ONLY),
    "HDG2": Product(frozenset({7}), _T.WATER_HEATER, OFF_HEAT, _PROG),
    "DARWIN_BOILER": Product(frozenset({4}), _T.THERMOSTAT, OFF_HEAT),
    "TD1": Product(frozenset({53}), _T.TOWEL_RACK, OFF_HEAT, winks=True),
    "BD0": Product(frozenset({41}), _T.RADIATOR, OFF_HEAT, winks=True),
    "HE3Z": Product(frozenset({64}), _T.THERMOSTAT, OFF_HEAT),
    "PASS_APC_BOILER": Product(frozenset({1}), _T.GAZ_BOILER, OFF_HEAT),
    "PASS_APC_HEAT_PUMP": Product(frozenset({2}), _T.HEAT_PUMP, OFF_HEAT),
    "PASS_APC_HYBRID": Product(frozenset({3}), _T.HEAT_PUMP, OFF_HEAT),
    "UNDERFLOOR_HEATER": Product(frozenset({121}), _T.RADIATOR, OFF_HEAT),
    "CONSOLE": Product(frozenset({122}), _T.AC, AC_HVAC_MODES),
    "WALL_AIR_CONDITIONER": Product(frozenset({123}), _T.AC, AC_HVAC_MODES),
    "REMOTE_CONTROL": Product(frozenset({124})),
    # Not a ProductType of the vendor's : `fromProductId` answers UNKNOWN for
    # 55-57 and its app builds an unknown device. The heating circuits of an
    # Alfea are mapped here, so they need a name of their own.
    "TESC": Product(frozenset(range(55, 58)), _T.ZONE, slot=("Water circuit", 54)),
}


# The other half of the vendor's classification : `productId` says which part
# of an appliance a device is, `modelFamily` says what it heats or cools. Both
# are enums of Atlantic's own -- this is `ModelFamily.java`, every member of
# it. It is read only after `productId`, which is what keeps a gateway from
# being typed by the installation it fronts : the Navizone sends
# `Air_Conditioning` and is a hub. See docs/decisions.md.
#
# `Heat_Interface_Unit` and `Double_Flow_Ventilation` are the two members left
# out : nothing here is either, and guessing a type for hardware nobody has
# reported is how a device ends up with entities it cannot drive.
MODEL_FAMILIES: dict[str | None, CozytouchDeviceType] = {
    "Air_Conditioning": CozytouchDeviceType.AC,
    "Boiler": CozytouchDeviceType.GAZ_BOILER,
    "Connectivity_Box": CozytouchDeviceType.HUB,
    "Heat_Pump": CozytouchDeviceType.HEAT_PUMP,
    "Hybrid_Heat_Pump": CozytouchDeviceType.HEAT_PUMP,
    "Radiator": CozytouchDeviceType.RADIATOR,
    "Thermodynamic_Water_Heater": CozytouchDeviceType.WATER_HEATER,
    "Thermostat": CozytouchDeviceType.THERMOSTAT,
    "Towel_Dryer": CozytouchDeviceType.TOWEL_RACK,
    "Underfloor_Heater": CozytouchDeviceType.RADIATOR,
    "Water_Heater": CozytouchDeviceType.WATER_HEATER,
}


# What a room is, given the interface it hangs off. Only the heating circuit
# of an Alfea is told apart : behind every gateway a room is a room, which is
# what the vendor's own client does -- one class for the lot, and the
# capabilities decide what it offers. The gateway does not say whether the
# room holds a radiator or an air conditioner ; the room's 103026 does, and
# `apply_capabilities` reads it. See docs/decisions.md.
ROOM_BEHIND: dict[str | None, tuple[CozytouchDeviceType, dict, str, dict]] = {
    "CESA_V2_MAIN_COMPONENT": (
        CozytouchDeviceType.THERMOSTAT,
        CIRCUIT_HVAC_MODES,
        "Heating circuit",
        {},
    ),
}

# Every other interface answers the same : a room.
ROOM_ANYWHERE = (CozytouchDeviceType.ROOM, AC_HVAC_MODES, "Room", _AC_ROOM)


def product_type(productId: int | None) -> str | None:
    """The vendor's name for what a productId is, or None for one it skips."""
    if productId is None:
        return None
    return next(
        (name for name, product in PRODUCTS.items() if productId in product.ids), None
    )


def driven_over_overkiz(productId: int | None) -> bool:
    """Whether the vendor's app drives this device over Overkiz alone.

    See docs/decisions.md.
    """
    return (product_type(productId) or "").startswith("PASS_APC")


def room_index(productId: int) -> int:
    """The number a room is called by, counted inside its own block.

    Atlantic numbers rooms `ROOM_0` to `ROOM_19` over two blocks, 26-30 and
    97-111. The names here count from one inside each block, which is what the
    branches did and what an existing install already shows.
    """
    return productId - 25 if productId <= 30 else productId - 96


def slot_of(kind: str | None) -> tuple[str, int] | None:
    """The word and the base a product named after its position counts from."""
    product = PRODUCTS.get(kind or "")
    return product.slot if product else None


def winkable(kind: str | None, masterKind: str | None) -> bool:
    """Whether capability 100078 is a control here rather than a reading."""
    if kind == "TH_ZONE":
        # Behind one of those hubs it is a TransverseUI, which winks ; behind
        # anything else the factory builds nothing at all.
        master = PRODUCTS.get(masterKind or "")
        return master is not None and master.zones_wink
    product = PRODUCTS.get(kind or "")
    return product is not None and product.winks


def kind_of(
    kind: str | None, modelFamily: str | None, masterKind: str | None
) -> tuple[CozytouchDeviceType, dict, dict]:
    """The type, the modes and the flags of a product type.

    A product type no table names falls back on the family the device
    declares, and on unknown where it declares none.
    """
    if kind == "ROOM":
        # No parent on the account : answered as an air conditioner. A room is
        # a clim far more often than not, and refusing to answer would drop
        # the entities of anyone whose gateway is not set up.
        # A room carries its own flags, never its parent's : the interface of
        # an Alfea has no climate capability and its circuits do, and letting
        # one inherit the other emptied the circuit's modes. See
        # docs/decisions.md.
        deviceType, modes, _, flags = ROOM_BEHIND.get(masterKind, ROOM_ANYWHERE)
        return deviceType, modes, flags
    product = PRODUCTS.get(kind or "")
    if product is not None and product.type is not None:
        return product.type, product.modes, product.flags
    return MODEL_FAMILIES.get(modelFamily, CozytouchDeviceType.UNKNOWN), OFF_HEAT, {}


def name_of(
    modelId: int,
    kind: str | None,
    productId: int | None,
    masterKind: str | None,
    zoneName: str | None,
    fallbackName: str | None,
) -> str:
    """What a device is called.

    A slot is named after its room, with the vendor's own index where the
    account names no zone. Anything else is named by the catalogue ; where
    it is not, by the device : nobody should read "Unknown product" for
    hardware the API describes.
    """
    word, index = None, 0
    if kind == "ROOM" and productId is not None:
        word = ROOM_BEHIND.get(masterKind, ROOM_ANYWHERE)[2]
        index = room_index(productId)
    elif (slot := slot_of(kind)) and productId is not None:
        word, base = slot
        index = productId - base
    if word is not None:
        return f"{word} ({zoneName})" if zoneName else f"{word} (#{index})"

    return (
        MODEL_CATALOGUE.get(modelId)
        or fallbackName
        or "Unknown product (" + str(modelId) + ")"
    )


def derive(
    modelInfos: ModelInfos,
    productId: int | None,
    modelFamily: str | None,
    masterKind: str | None,
    zoneName: str | None,
    fallbackName: str | None,
) -> None:
    """Fill in what the API's own classification says of a device.

    See docs/decisions.md.
    """
    kind = product_type(productId)
    if winkable(kind, masterKind):
        modelInfos.winkable = True

    modelInfos.type, modelInfos.HVACModes, flags = kind_of(
        kind, modelFamily, masterKind
    )
    for flag, held in flags.items():
        setattr(modelInfos, flag, held)

    modelInfos.name = name_of(
        modelInfos.modelId, kind, productId, masterKind, zoneName, fallbackName
    )


# 3. What the device reports.


def apply_capabilities(
    modelInfos: ModelInfos, capabilities: dict[int, str]
) -> None:
    """Let the device have the last word about itself.

    What it is was settled above ; what it has is the device's own to say,
    and each kind of saying has its module : a room's options in `room.py`,
    the modes and speeds it runs in `air.py`, a tank's heating range in
    `tank.py`. See docs/decisions.md.
    """
    # An empty list is a device whose capabilities have not arrived yet --
    # `account.py` creates one that way and fills it on the first poll -- and
    # not a device that reports nothing. Reading it as the latter drops the
    # modes of every device between setup and the first poll.
    if not capabilities:
        return

    # A heating circuit reports its own water side, which no room slot does,
    # so it is offered as a device whether a room drives it or not (issues
    # #110, #219). See docs/decisions.md.
    if modelInfos.type is CozytouchDeviceType.ZONE and modelInfos.name.startswith(
        "Water circuit"
    ):
        modelInfos.type = CozytouchDeviceType.THERMOSTAT
        return

    if modelInfos.type is CozytouchDeviceType.ROOM:
        apply_room(modelInfos, capabilities)

    apply_air(modelInfos, capabilities)
    apply_tank(modelInfos, capabilities)
