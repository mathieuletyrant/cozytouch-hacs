"""Which devices the dump marks as driven over Overkiz.

The setup view carries no flag for it : an Alfea (#229, #231, #236) and a
Naema 2 Duo 35 (#252) look like any other device there, only with their
controls null and their writes refused, because the app drives them over
Overkiz and Magellan holds a mirror. What does set them apart is the
consumption endpoint : on those four reports a series names the device, by
`deviceId`, and carries its `deviceUrl` ; on every account driven over
Magellan alone (#237, the fork's Duralis capture) both are null. #252's also names a
second device the setup view does not list.

The dump keeps the URL's scheme and gives its address a stand-in, the one
the Overkiz setup of the same dump gives it (`test_overkiz_dump.py`), so a
series can be matched to the Overkiz device it meters.
"""

import asyncio
from types import SimpleNamespace

from custom_components.cozytouch_cloud import diagnostics
from custom_components.cozytouch_cloud.account.account import device_urls
from custom_components.cozytouch_cloud.diagnostics import series_urls
from custom_components.cozytouch_cloud.magellan.client import Client
from custom_components.cozytouch_cloud.overkiz.dump import Addresses

# #252's three series, with made-up URLs in the Overkiz shape.
NAEMA = [
    {"deviceId": 503755, "category": 2, "deviceUrl": "io://1234-5678-9012/1#1"},
    {"deviceId": 503755, "category": 1, "deviceUrl": "io://1234-5678-9012/1#1"},
    {"deviceId": 27400878, "category": 1, "deviceUrl": "io://1234-5678-9012/2#1"},
]

# #237's : one series for the whole setup.
SETUP_WIDE = [{"deviceId": None, "category": 1, "deviceUrl": None}]


def test_a_series_naming_a_device_and_its_url_marks_it():
    assert device_urls(NAEMA) == {
        503755: "io://1234-5678-9012/1#1",
        27400878: "io://1234-5678-9012/2#1",
    }


def test_a_setup_wide_series_marks_nothing():
    assert device_urls(SETUP_WIDE) == {}


def test_no_answer_marks_nothing():
    assert device_urls(None) == {}
    assert device_urls([]) == {}


def test_the_gateway_is_redacted_and_the_address_numbered():
    """The gateway is a serial and the address names the hardware ; the
    scheme and the part after `#` are what the dump is read for.
    """
    addresses = Addresses()

    assert addresses.stand_in("io://1234-5678-9012/4108001#1") == (
        "io://**REDACTED**/1#1"
    )
    assert addresses.stand_in("io://1234-5678-9012/4108001#8") == (
        "io://**REDACTED**/1#8"
    )
    assert addresses.stand_in("io://1234-5678-9012/9317102") == "io://**REDACTED**/2"
    assert addresses.stand_in("no scheme here") == "**REDACTED**"


def test_a_device_the_setup_view_does_not_list_says_so():
    account = SimpleNamespace(devices=[{"deviceId": 503755}], consumptions=NAEMA)

    assert series_urls(account.devices, account.consumptions, Addresses()) == {
        503755: {"url": "io://**REDACTED**/1#1", "listed": True},
        27400878: {"url": "io://**REDACTED**/2#1", "listed": False},
    }


def test_the_dump_keeps_the_stand_in_and_redacts_the_series(monkeypatch):
    """`deviceUrl` stays redacted where the answer carries it ; the mark sits
    under a key of its own, so the redaction leaves its stand-in alone. No
    device here is one the app drives over Overkiz, so that server is not
    asked.
    """
    monkeypatch.setattr(diagnostics, "describe_account", lambda account, entry: {})
    account = SimpleNamespace(
        online=True,
        outage_report=dict,
        write_refusals=[],
        writes=[],
        consumptions=NAEMA,
        consumptions_status=200,
        consumption_declared=lambda: None,
        fetch_capability_catalogue=lambda: asyncio.sleep(0, {}),
        fetch_tariffs=lambda: asyncio.sleep(0, {"setup": None, "defaults": None}),
        tariff_writes=[],
        devices=[{"deviceId": 503755}],
    )
    account.may_be_on_overkiz = lambda: Client.may_be_on_overkiz(account)
    entry = SimpleNamespace(
        runtime_data=SimpleNamespace(
            account=account, magellan=account, hubs={}, overkiz=None
        ),
        options={},
        data={},
        subentries={},
    )

    dump = asyncio.run(diagnostics.async_get_config_entry_diagnostics(None, entry))

    assert dump["overkiz"][503755] == {"url": "io://**REDACTED**/1#1", "listed": True}
    assert dump["overkizSetup"] is None
    assert dump["consumptions"]["answer"][0]["deviceUrl"] == "**REDACTED**"
