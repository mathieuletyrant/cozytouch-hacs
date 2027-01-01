"""Every `_attr_` an entity sets is one Home Assistant reads.

An `_attr_` name Home Assistant does not know is accepted silently and read by
nothing : the climate entity set `_attr_native_step`, a number entity's name,
so the setpoint step the device declares (294) never reached the card. This
holds every entity class to the names its Home Assistant bases declare, on
whichever release the job installed.
"""

import importlib
import inspect
import pkgutil
import re

import pytest

import custom_components.cozytouch_cloud as package

ASSIGNED = re.compile(r"self\.(_attr_\w+)\s*(?::[^=]+)?=(?!=)")


def entity_classes():
    for module in pkgutil.walk_packages(package.__path__, f"{package.__name__}."):
        try:
            loaded = importlib.import_module(module.name)
        except ImportError:
            # llm.py needs homeassistant.components.llm, which the floor lacks.
            continue
        for _, cls in inspect.getmembers(loaded, inspect.isclass):
            if cls.__module__ == loaded.__name__ and any(
                base.__module__.startswith("homeassistant.") for base in cls.__mro__
            ):
                yield cls


def ha_names(cls) -> set[str]:
    return {
        name
        for base in cls.__mro__
        if base.__module__.startswith("homeassistant.")
        for name in (*vars(base), *getattr(base, "__annotations__", {}))
    }


@pytest.mark.parametrize("cls", list(entity_classes()), ids=lambda cls: cls.__name__)
def test_every_attr_set_is_one_home_assistant_reads(cls):
    known = ha_names(cls)
    unknown = {
        name
        for name in ASSIGNED.findall(inspect.getsource(cls))
        if name not in known
    }

    assert not unknown
