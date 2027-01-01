"""Put the repository root on the path so custom_components is importable."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from types import SimpleNamespace

import pytest


class _EveryDeviceRegistered:
    """A registry holding whatever is asked for, under its identifier."""

    def async_get_device_by_identifier(self, identifier, config_entry_id):
        return SimpleNamespace(id=f"registry-id-of-{identifier[1]}")


@pytest.fixture(autouse=True)
def gateway_lookup(monkeypatch):
    """Stand-in coordinators carry no hass : the link is looked up here, and
    declared by registry id at the floor as at the pin.
    """
    from custom_components.cozytouch_cloud.account import device_link

    monkeypatch.setattr(
        device_link.dr, "async_get", lambda hass: _EveryDeviceRegistered()
    )
    monkeypatch.setattr(device_link, "_VIA_DEVICE_ID_SUPPORTED", True)
