"""Which devices the dump marks as driven over Overkiz.

The setup view carries no flag for it : an Alfea (#229, #231, #236) and a
Naema 2 Duo 35 (#252) look like any other device there, only with their
controls null and their writes refused, because the app drives them over
Overkiz and Magellan holds a mirror. What does set them apart is the
consumption endpoint : on those four reports a series names the device, by
`deviceId`, and carries its `deviceUrl` ; on every account driven over
Magellan alone (#237, the fork's Duralis capture) both are null. #252's also names a
second device the setup view does not list.

The dump keeps the URL's scheme, so the next report says whether it is
`io://`, Overkiz's radio protocol, which is what would settle it.
"""

import asyncio
from types import SimpleNamespace

from custom_components.cozytouch_cloud import diagnostics
from custom_components.cozytouch_cloud.account import device_urls
from custom_components.cozytouch_cloud.diagnostics import (
    driven_over_overkiz,
    scheme_only,
)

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


def test_only_the_scheme_of_the_url_is_kept():
    """The rest is the gateway's serial, which the dump never carries."""
    assert scheme_only("io://1234-5678-9012/1#1") == "io://**REDACTED**"
    assert scheme_only("no scheme here") == "**REDACTED**"


def test_a_device_the_setup_view_does_not_list_says_so():
    account = SimpleNamespace(devices=[{"deviceId": 503755}], consumptions=NAEMA)

    assert driven_over_overkiz(account) == {
        503755: {"url": "io://**REDACTED**", "listed": True},
        27400878: {"url": "io://**REDACTED**", "listed": False},
    }


def test_the_dump_keeps_the_scheme_and_redacts_the_series():
    """`deviceUrl` stays redacted where the answer carries it ; the mark sits
    under a key of its own, so the redaction leaves its scheme alone.
    """
    account = SimpleNamespace(
        online=True,
        write_refusals=[],
        writes=[],
        consumptions=NAEMA,
        consumptions_status=200,
        consumption_declared=lambda: None,
        fetch_capability_catalogue=lambda: asyncio.sleep(0, {}),
        devices=[{"deviceId": 503755}],
    )
    entry = SimpleNamespace(
        runtime_data=SimpleNamespace(account=account, hubs={}),
        options={},
        data={},
        subentries={},
    )

    dump = asyncio.run(diagnostics.async_get_config_entry_diagnostics(None, entry))

    assert dump["overkiz"][503755] == {"url": "io://**REDACTED**", "listed": True}
    assert dump["consumptions"]["answer"][0]["deviceUrl"] == "**REDACTED**"
