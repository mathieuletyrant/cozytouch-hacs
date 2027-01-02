# Decisions

Why the configuration is what it is. The workflows and the config files say
what happens ; this file says why, so that the reasoning does not have to sit
as a comment block on top of every setting.

One section per file, one entry per setting. An entry states the evidence and
its limits — what was measured, on what, and what the measurement does not
cover — in the same way a commit message here does.

Files written before this convention still carry their reasoning inline :
`pyproject.toml`, the three requirements files, and the modules under
`custom_components/`. They are not being rewritten wholesale. A file moves
here when it is edited for some other reason.

## `scripts/test_ha/`

### A test Home Assistant, against a fake cloud rather than the account

Checking a change on a running Home Assistant used to mean the maintainer's
own install, on the real account -- and agents are kept off the account,
because a refused login is what can lock it. So a page was first seen after
a release.

The fake serves a diagnostics dump as the account, which is what a dump
already is : every device, every capability value, the setup's absence.
Writes are stored and served back. The only cloud behaviour it plays is what
a capture showed -- 102020 reaching every room, a gateway's 152 and 222
mirrored onto its rooms -- because anything guessed there would be tested
against itself. The integration is copied, not imported from the
repository, with its API address rewritten in the copy, so the code under
test is not edited to be testable. Home Assistant runs from a venv of its
own, `.venv-ha`, since its first start installs the frontend and the
default integrations' requirements, and the pinned test venv must not grow
them.

`navizone.json` is the 2026-09-25 Navizone dump (1758, rooms 557-559) with
the names, device ids, zone ids and setup id replaced, and the absence
cleared so a scenario starts from home.

## `.github/workflows/tests.yaml`

### ruff, and not `ruff format`

Check only. The tree is not formatter-clean, and reformatting it is a change
that should be reviewed on its own rather than folded into a lint pass.
`pyproject.toml` holds the configuration, including which rules are off and
why.

### The ruff job installs with pip, the pytest job with uv

Measured, not assumed : ruff is one small wheel, so pip fetches it in about
four seconds. Installing uv first to halve that costs three seconds, which
leaves nothing. The pytest job is where the installer is worth changing.

### The pytest job installs with uv

Nine tenths of this workflow was the installer, not the tests. On run
32898866439, pip took 47 s on the pinned environment and 96 s on the floor,
against 4 s of pytest and under a second of ruff ; the median run over the
preceding thirty was 92 s. The suite itself is not slow — 279 tests finish in
three seconds.

uv fetches and unpacks in parallel and reads a wheel's metadata without
downloading the whole file, which on a dependency tree of Home Assistant's size is
where the time goes. Measured on `requirements_test_min.txt`, cold cache :
96 s of pip becomes 9 s, with Home Assistant 2024.12.0 and the same 279 tests
passing. The whole step sequence, from `pip install uv` to the last
assertion, runs in 19 s.

What that does not cover : the pinned leg. No 3.14 interpreter is installable
off the runner, so 47 s is CI's own figure and the gain there is inferred
from the floor's.

### uv is pinned

Same reason `requirements_lint.txt` gives for pinning ruff : a tool that
arrives on its own can turn a green branch red without a commit. Bump it
deliberately.

### A venv, rather than `uv pip install --system`

`--system` is the shorter spelling, and it resolves whatever interpreter
`PATH` happens to hold — then refuses outright on one its distribution marks
as externally managed. The runner's is not, so `--system` would work there,
but it is the form that cannot be rehearsed anywhere else. The venv names the
interpreter instead of inheriting it.

Consequence worth knowing : `uv venv` does not put pip in the venv, so
`.venv/bin/pip` does not exist and the step that reports what was installed
uses `uv pip show`.

### Nothing is cached

A warm uv cache does the install in 0.7 s rather than 9 s. The cache is
444 MB for one matrix leg alone : restoring that costs about what the cold
install costs, and there would be two of them living under the repository's
cache quota to buy it.

### The matrix does not fail fast

One combination failing should not hide the result of the other. Which of the
two broke is the whole diagnostic.

### The two legs

`requirements_test.txt` on Python 3.14.2 is the pinned environment : what a
contributor's venv resolves to, and what CLAUDE.md tells you to build.
`requirements_test_min.txt` on Python 3.13.7 is the floor `hacs.json`
declares, tested so that the declaration keeps meaning something ;
`tests/test_floor.py` is the part of the suite that leg exists for.

The floor is 2025.4.0, and it was found by running that suite rather than by
reading a changelog. Config subentries — one entry per account, one subentry
per device — are absent from 2025.2.0, and the whole 2025.3.x line cannot be
installed at all : it pins an `aiohttp` release PyPI has since yanked.
`requirements_test_min.txt` carries the same reasoning inline, at more
length.

### A job named `pytest`, on top of the matrix

Everything outside the workflow refers to a check by its name, and a matrix
renames every job it touches : `pytest` became `pytest (HA … on Python …)`,
twice. Anything that required the old name — the branch protection rule
requiring `ruff`, `pytest` and `validate-hacs` above all — then waits forever
for a check that no longer reports, which looks exactly like the tests never
starting.

So the name stays, on a job that does nothing but agree with the matrix.
`needs` on a matrix job is the aggregate : success only if every leg
succeeded. `if: always()` because a skipped job reports neither pass nor fail,
and the point of this one is to always report something.

### Python is pinned down to the patch

Not `"3.14"`. Home Assistant pins its Python floor that precisely — 2026.11.1
needs >= 3.14.2 — so a floating minor would let the runner image decide which
Home Assistant is installable, which is the drift the pinned requirements
exist to remove.

### The jobs that pin a patch pin their runner too

`actions/setup-python` installs from a manifest built per Ubuntu release,
and a patch it never built for that release is not installable there. When
`ubuntu-latest` moved to 26.04 (November 2026), every job asking for 3.14.2
or 3.13.7 failed at setup, before any test ran : the manifest carries both
for 22.04 and 24.04 only, and its 26.04 builds start at 3.14.6. `main` went
red on the push for #170 and the next pull request with it.

So `pyright` and the pytest matrix run on `ubuntu-24.04`. The patch pin is
the point (the section above), so the runner follows it rather than the pin
following the runner. `ruff` asks for `"3.14"`, which any image resolves,
and stays on `ubuntu-latest`. Moving these jobs to 26.04 means raising the
pins past what it was built for, which for the floor job is raising the
floor -- the maintainer's call (CLAUDE.md, *Tests*).

### pyright, on the typed core

The declared fields on `ModelInfos`/`CapabilityInfos` are only worth what
checks them, and until this job nothing did. `pyproject.toml` scopes pyright
to the typed core, where the declarations live and are read -- its
`include` is the list, grown since from `infos.py`, `model.py` and
`capability.py` -- rather than the tree : the platforms and the hub read
Home Assistant's heavily-typed API, and making them pyright-clean is its own
project, not a line in this one. Basic mode for the same reason.

`pythonVersion` is `"3.13"`, the floor's Python, not the pinned 3.14 : syntax
the floor cannot parse has to fail here, and anything 3.13 accepts 3.14
accepts too.

The pin is `requirements_typecheck.txt`, its own file, because pyright needs
the full test environment to resolve the `homeassistant` imports — it cannot
live in `requirements_lint.txt` without dragging Home Assistant into the ruff
job. It started inline in the workflow ; it moved to a file when
`.claude/hooks/session-start.sh` needed the same pin, so that a cloud session
has the same three checks as CI without a second copy to keep in step.

Measured before wiring it up : 11 errors on the scope, of which 10 were the
missing venv configuration and one was real — `get_model_infos` could assign
a `str | None` device name into the zone's `name` field, which the
`(deviceName or "")` guard hid from the checker. The run that stays green is
the run that found one.

## `custom_components/cozytouch_cloud/magellan/binary_sensor.py`

### Two connectivity sensors, not one

`isAvailable` (the cloud's per-device reachability) and `online` (the account's
session, the existing CloudConnectivity sensor) are two different questions,
and the DeviceAvailability sensor keeps them apart rather than folding them.

Folding — `is_on = online and isAvailable` — was considered and rejected: a
single sensor could not say *which* was down when it read off, and the whole
value of `isAvailable` is telling "the cloud is unreachable" from "this one
device is". So there are two connectivity binary sensors on each device: the
account session (same answer everywhere) and this device's own availability.

`is_on` is the raw `isAvailable`, no gateway→child derivation: the cloud
already marks a child unavailable when its gateway drops (every capture where
one device is false has the whole account false), so deriving it again would
only risk contradicting the field. When the session drops the sensor keeps its
last value and stays available itself — consistent with the 429 backoff, which
holds last values rather than flapping every entity unavailable; the
CloudConnectivity sensor is what says whether the reading is still fresh.
Absent field reads as unknown, never a guessed state.

Enabled by default, unlike the static descriptors: it is one sensor per device
and it is the answer to "is my device reachable", which the freshness sensor
(`last_device_update`) cannot give — a healthy but idle device has an old date
without being down.

## `custom_components/cozytouch_cloud/magellan/capability.py`

### Capability 218 is a connectivity code, and was never a wifi flag

218 was mapped as a boolean binary sensor whose `is_on` was `value == "1"`.
It read permanently "disconnected" on working hardware, because the value is
never "1": across 42 models in the capture corpus it is "0" (92 readings) or
"4" (6), never "1". It was then surfaced raw and off by default, with this
entry saying plainly that nothing decoded the 0/4 value space -- not the
decompiled Dart, not the Kotlin SDK, not any reflected enum, which confirmed
only the name: id 218 -> case 2 -> `wifiConnected`.

That name was the whole problem. Atlantic's own catalogue calls 218
`ConnectivityDiagnosis`, "Defines the connectivity of our system", and
publishes the codes it answers at
`GET /magellan/productmodels/connectivitydiagnosis` -- seven of them, each
with a description and the vendor's own troubleshooting text:

| | |
| --- | --- |
| 0 | connectivity OK, no error |
| 1 | the product is unreachable, and the Cozytouch bridge is fine |
| 2 | the Cozytouch bridge is offline |
| 3 | the product is unreachable, and the Navilink interface is fine |
| 4 | the Navilink interface is offline |
| 5 | a technical issue in Atlantic's cloud |
| 6 | maintenance |

So the corpus reads exactly as it should: 92 devices saying "no error" and 6
saying "the Navilink interface this hangs off is offline". Nothing was ever
broken about the value; the mapping was asking it a question it does not
answer.

The row is renamed and reads its codes. It stays a diagnostic and stays off
by default: per-device reachability is still `isAvailable`, which is what the
app uses, and this is a fault code rather than a live link state. A zone
still gets nothing at all, having no readings to go with it.

The rename changes what the entity is called for anybody who had enabled it.
Its unique id is built from the capability id and does not move, so no history
is lost, and the old name asserted something false.

### An electric heater's action is the element (153), not the mode (181)

181 carries the mode a device is really running, as against the one it was
asked for, and the climate entity turns it into an `HVACAction`. On a radiator
that reads `heating` from the moment the thing is switched on : 181 says heat,
and heat is what it says whether or not the element is drawing.

gduteil/cozytouch#68 is that seen from a dashboard. A Sauter Tahual behind a
CozyBox, setpoint 19, room 22.95, and Home Assistant reporting that the
radiator was heating. Its dump has `153` -- the element -- reading 0, which is
the answer: on, at temperature, idle.

153 is not new here. It already ships as a binary sensor, named `resistance`
on an electric heater and `flame` on a boiler, so what it means is established
in the mapping rather than guessed for this. The wiring is narrow on purpose:
`heatingActiveCapabilityId` is set only for `ELECTRIC_HEATERS`, and only when
the device reports 153. It can only ever turn `HEATING` into `IDLE` -- off
stays off, and nothing else is second-guessed.

Limits. The only capture is one radiator idling, 153 at 0 with the room three
degrees over setpoint; nobody has sent a paired reading of the same radiator
drawing. The reading rests on what the mapping already calls the capability,
not on that pair. **Boilers are deliberately left out** even though 153 is the
flame there : a boiler's flame can be lit for domestic hot water while the
central heating circuit is genuinely idle, so the same rule would report the
opposite error on hardware nobody has a dump for. Air conditioners too -- 153
is reported on the room slots behind a Navizone and reads 0 on every one of
them, which is either an idle compressor or a field the hardware never fills,
and one dump cannot say which.

### Capability 100450 `activationProgAnticipation` is a switch

The vendor app's "Anticipation de chauffe" toggle, per room: on, the device
starts early so the room is at temperature at the scheduled time; off, it
starts heating at the scheduled time. Promoted from a self-describing raw
sensor to a writable switch on a live experiment (2026-08-29): the toggle
was flipped Off on one of three room ACs and the diagnostics dump read back
`100450 = "0"` on that unit with a `modificationDate` stamped at the moment
of the toggle, `"1"` untouched on the other two -- and 100450 was the *only*
capability whose date moved, so the app writes this id directly rather than
through a sibling.

Limits: verified on models 557-559 behind the Navizone, always as 0/1.
Rooms behind a CozyBox report the id too and no longer get the switch : *A
room anticipates its schedule when 217 says so*. The companion
103450 (`progMilestoneAnticipationState`, presumably "currently
anticipating") appears on no captured hardware and stays self-describing.

### Capability 171 `awayCooling` is read-only, where 172 is a number

171 sits next to 172 `awayHeating`, which has been the writable
`away_mode_temperature` since long before this entry. The name comes from the
decompiled app (`docs/research/methods.md`), and the capture corpus
agrees on the unit without exception : 35.0 on all eight models that report it
(211, 422, 1444, 1693, 1715, 1758, 1941, 2145), against 17.0 for the heating
side on the boiler the mapping was read from.

What no capture shows is anything writing it. 172 is a number because the app
offers that setting and a dump read the written value back ; nothing equivalent
was seen for 171, and every reading of it is the same untouched 35.0. So it is
a temperature sensor, diagnostic, `enabled_by_default` False -- the unit is
known, the direction is not. Promoting it takes one person moving the absence
cooling setpoint in the app and a dump showing 171 followed.

It carries the same `awayModeTemperatureAvailable` gate as 172, for the reason
given there : an air conditioner stores an absence setpoint and never acts on
it.

The heat-pump branch used to carry `# capability.highestValueCapabilityId =
171` commented out, which would have read the absence setpoint as a maximum
bound. It was never live and is now gone.

## `custom_components/cozytouch_cloud/magellan/model.py`

### 1734-1737 are the room air conditioners a gateway numbers past its fifth (issue #61)

One household (issue #61, September 2026) runs nine room units behind a
single HUB Cozytouch (1457). The API names them `ROOM_0` to `ROOM_8` and
hands the first five the ids 557-561, then jumps : `ROOM_5` is 1734 and
`ROOM_6`, `ROOM_7`, `ROOM_8` are 1735, 1736, 1737, with `productId` running
97-100 where the first block runs 26-30. So 1734, mapped earlier on its own
from a single report, was the first id of a second block rather than a
separate product, and the three after it are the same thing : the
`iothubChildrenIds` tag is a `THZONE_n` on every one of them, `masterDeviceId`
is the hub, and the reporter calls the units a "Murao" -- the Atlantic
wall-mounted split, sold in multi-split sets, which is what nine indoor units
on one gateway would be.

What the dump shows is the same capability id set on 1734, 1735, 1736 and
1737, id for id -- 77 of them, the climate ids, both program blocks, the fan
and louver ids 100801/100803, the eco flag 100507 -- and 557 differs from
them only by four more : 341, 347, 348 and 100100. The values read as an air conditioner
too : 100022 is 415 on all of them, the same bitmask the 557-561 units carry
for {off, auto, cool, heat, fan_only, dry} ; 1736 was captured cooling, with
7 and 181 both at 3 and its cooling setpoint at 16.0 ; and every fan and
louver value falls inside the vocabularies `model.py` declares.

So the branch condition widens from `modelId == 1734` to `1734 <= modelId <=
1737` and nothing else changes : the same flags 1734 had, the same
`(#n)` fallback name counted from 1734 -- which almost nobody sees, since a
hub child always carries a zone name and that is what the entity is called.

Limits. The range stops at 1737 because that is where this household stops ;
a tenth room would arrive unmapped and ask for its own report, which is the
right failure -- the ids are not known to be per-slot the way the THZONE ones
are. The eco gate that 557-561 carry (`ecoModeAvailable = False`) now covers
1734-1737 too. It was held back here for want of a statement about what the
app shows, since reading 100507 at 0 on every one of them says nothing about
whether the app exposes it. The statement came from the same household, which
owns both ranges : no eco mode appears on any of its rooms. Two other things
agree with it -- the two ranges declare identical feature bitfields (100002
`ventilation_options_supported` 111, 100021 `ventilation_controls_supported`
201, 100004 `ventilation_controls_available` 197), so they are one class as
far as the vendor is concerned ; and the app has no availability data for the
eco mode at all, where every neighbouring feature has an Available/Supported
pair -- `IVentilationFeature` declares `isSavingEnergyModeEnabled()` alone,
and neither `VentilationOption` nor `VentilationControls` names an energy
member. So this is not derivable from a capability, and the flag stays.
(Overturned by #246 : 217 carries it. See *A room's eco mode is the energy
saving bit of 217*.)

An eco switch disappears from an install that has 1734-1737. It wrote to a
capability the vendor's own app does not offer, which is the reason to take
the removal rather than keep a control that looks like it does something. The `(#n)` numbering was left alone rather than
made to read `#6` for 1734 : it would rename an existing model's fallback on
the strength of one household's slot order.

### Thirty-eight boilers named from the vendor's catalogue, and nothing else claimed

`GET /magellan/productmodels/models/{modelId}` answers for any model id, not
only the ones an account owns (`docs/api-surface.md`). It gives the vendor's
`longName`, a `commercialReference`, and a `productId`. That is `model.py`'s
first column, published -- and it is where ids 1-12, 54 and 55 come from.

They are the Naema and Naia, both generations, filling in around the three
ids (56, 61, 65) that were already mapped from real reports. All of them
report `productId` 1, which the Android app's own `ProductType` table calls
`PASS_APC_BOILER` -- and every one of the seventeen ids in that family this
table already knew is mapped `GAZ_BOILER`, with no exception. Seventeen
independent agreements is what the inference rests on.

What they declare is deliberately the minimum: the name, the type, and the
off/heat pair. No flag. There is no capture for any of them, and the three
boilers mapped from real reports declare exactly this and nothing more, so
copying that shape claims no more than the evidence does. The fall-through
already gave these ids `{off, heat}`, so nothing a device *does* changes --
what changes is the name (`Unknown product (1)` becomes `Naema Micro 30`), the
type, and the repair that used to ask a reporter for a dump the catalogue
already answers.

They share one branch and a name table rather than one `elif` each, because
the body is identical and only the commercial name differs. Two names repeat
across ids (257/260, 258/261); they are distinct models in the vendor's
catalogue and stay distinct here.

**The other ~165 ids sharing `productId` 1 are deliberately left unmapped.**
They are Guillot collective boilers -- VARMAX, VARBLOK, VARFREE, CONDENSINOX
-- a product class nobody has ever reported running through this integration.
The argument that makes the Naema safe (a family with seventeen confirmed
members) does not reach them, and mapping a model is what *stops* the
unknown-model repair asking its owner for a dump. Naming a line we have never
seen would trade away the only signal that would tell us it exists.

Limits. The catalogue gives a name; it says nothing about capabilities, modes
or flags. A boiler here that turns out to need a flag will need a dump like
any other. **The nine Alfea heat pumps the same sweep returned (25, 29, 32,
34-39) were deliberately left out**: `CozytouchDeviceType.HEAT_PUMP` wires
`currentTemperatureAvailableZ1` / `Z2`, `HeatingModes` and
`exhaustTemperatureAvailable`, and every mapped heat pump got those from a
capture. Naming them would mean guessing which zones they report, which is
the one thing this table must not do.

The sweep itself stopped at model id 56 when this was written
(the per-id sweep was resumable); it has since been finished,
and what that changed is the entry below.

### The whole catalogue ships, as a name and nothing more

A per-id sweep finished what the boilers entry above
started : 1759 rows, every id `GET /magellan/productmodels/models/{id}` answers
for, up to 2450. `model_catalogue.py` is that table, verbatim, minus the 101
rows whose name is a firmware slot rather than a product -- `BD1 DEFAULT`,
`ROOM_0`, `UI_3`, the `GENERATOR_n` nodes. 1583 names, of which 1526 belong to
ids this table has no branch for.

It is read in one place, the fall-through at the end of `get_model_infos`, and
it sets the name and nothing else. The type stays `UNKNOWN`, the modes stay the
off/heat pair the fall-through always gave, and `get_unmapped_models` keys on
the type -- so every repair that asked its owner for a dump still asks. What
changes is that the dialog is about "Alfea Extensa A.I. 3 R32" instead of
"Unknown product (207)", which is the difference between a reporter recognising
their hardware and not.

This is the opposite trade from the boilers above, and deliberately so. Mapping
a model *silences* the repair, which is why only 38 of these 1583 were mapped :
naming one in the fall-through costs nothing, because the signal that the model
exists is untouched. The names are kept in the vendor's own spelling, capitals
and all -- `BILBAO 4 H 0750W BLC` reads oddly in Home Assistant, but inventing
a prettier form for 1526 products nobody here has seen would be a guess per
product.

Limits. A name is all it is : no capabilities, no modes, no flags, and no type.
`productId` was dropped from the shipped table -- it groups the catalogue into
families (1 boilers, 2 heat pumps, 47/62 water heaters, 53/64 radiators) and
that grouping is exactly the inference the boilers entry argues has to be
earned family by family, not read off a column.

### Seven names the vendor spells differently

The same sweep is checkable against the branches, and it contradicts seven of
them on a point of fact rather than of style :

| id | was | now | what the catalogue says |
| -: | --- | --- | --- |
| 418 | Atlantic Loria Duo 6006 | Loria 3 Duo R32 | 416-425 is a contiguous Loria R32 block; 418 is `LORIA 3 DUO R32`, and the Loria Duo 4/6-8 are ids 575-578 |
| 1543, 1546, 1547, 1551 | Asama Connecté II **Ventilo** … | Asama Connecté II … | the catalogue enumerates the whole line as wattage × colour (1540-1555) with no Ventilo variant, and these four land on a cell each |
| 1622 | Thermor Riva 5 | Riva 5 étroit 1300W BLC | `RIVA 5 ETROIT 1300W BLC BRI`; the plain Riva 5 is 1559-1561 |
| 2374 | Explorer EVO 3 (260L) | Explorer EVO 3 (270L) | `AE CV5 DACH FS 270L PE COIL (DE)` |

The forty-odd other disagreements are left alone : they are the branches
spelling a readable name where the catalogue has an internal reference
(`Calypso 200L` against `TD 200 VS AT 1200M TYB V5S`) or a slot placeholder
(`Naviclim Hub` against `CLIF Default`), and the readable one is the point.
Nothing here touches a type, a mode or a flag -- the seven are names on
hardware nobody here owns, and the evidence is a name.

### A model the catalogue drops keeps its name (issue #198)

The 2026-11-10 read of `/magellan/productmodels/models` came back without
180 ids the previous one listed : radiators between 595 and 1037 (Agilia,
Divali, Oniris, Ipala, Bilbao 3, Ovation 3, Emotion 3/4, Equateur 3/4,
Galapagos, Tatou, Hekla, Gyali, Kenya, Nirvana Neo, Maradja, Malao…) and
the TAHUAL towel racks 1636-1638, productId 53. Nothing says why ; a range
taken off sale is the likeliest reading, and none of it says the hardware
stopped answering.

They stay in `model_catalogue.py` and `model_product_ids.py`, listed in
`DROPPED_FROM_CATALOGUE`. Taking them out would turn a radiator already on
somebody's wall back into `Unknown product (…)`, and take the TAHUAL off the
towel-rack branch wherever no `productId` comes with the model id -- for
nothing the device itself changed. `tests/test_model_catalogue_sync.py`
holds the tables to the file minus that set, checks every dropped id is
still named, and fails if the catalogue lists one again, so the set cannot
outlive the drop. The maintainer's call, made for #198.

Limits. One read, one list : whether these ids will come back, or whether a
productId will be reassigned under them, is unknown. A changed `productId`
on an id still listed is not covered by this and stays the maintainer's.

### A room slot is whatever its gateway drives, not an air conditioner (issue #172)

`557-561` was read as "air conditioner room unit" from the accounts that had
one. It is not a product: it is the *room's index* behind a gateway. Issue
gduteil/cozytouch#172 (September 2026) is the same five ids reporting Sauter
connected radiators, and the two are indistinguishable device-side:

| | Navizone account (Mathieu, 28/08) | CozyBox account (issue #172) |
| - | - | - |
| `modelId` / `productId` | 557-559 / 26-28 | 557-560 / 26-29 |
| `longName` | `ROOM_0`… | `ROOM_0`… |
| `modelFamily`, `productRange` | null | null |
| gateway | 1758, `Air_Conditioning` | 2447, `Connectivity_Box` |

So the gateway is the only thing that differs, and `get_model_infos` gains a
fourth input for it. Resolving it needs the account's whole device list
(`masterDeviceId` is an id, not a model), which is why every caller now goes
through `get_device_model_infos(devices, dev, zoneName)` instead of calling
the table with a bare model id -- a caller that passed the id alone got the
wrong answer silently, and there were seven of them.

The radiators get `CozytouchDeviceType.RADIATOR`, a member added next to
`TOWEL_RACK` rather than reusing it: the API's own `ProductMainFamily` splits
`Radiator` from `Towel_Dryer` (read in the app, `docs/research/methods.md`), and the
reporter's first complaint after "it is not an air conditioner" would have
been "it is not a towel rail". The wiring is the towel rail's, via
`ELECTRIC_HEATERS` in `capability.py`; the one id where they part is 100506,
which stays dropped for towel dryers only -- no capture has one reporting it,
and the room radiators both report it and are sold on presence detection.

Limits, and they are real.

*The gateway is a proxy, not the answer.* Sauter sells the CozyBox for
radiators **and** heat pumps, so "behind a 2447" does not mean "radiator" in
general -- it means "not an air conditioner", which is the half that fixes
this report. A CozyBox driving a reversible heat pump would be named wrong
here. It stays this way because the alternative is worse: nothing the child
reports separates the two. The corpus was checked id by id --

- 100022 (`supportedSystemOperatingMode`, the HVAC-mode bitmask) reads 415 on
  the radiators and 415 on the 1734-1737 air conditioners. Useless.
- 166 reads 17 = {off, heat} on the radiators, but it is the *currently
  permitted* mask: the same Navizone air conditioners read 9 = {off, cool}
  under a summer lock and 411 elsewhere. An air conditioner under a winter
  lock would read 17 too.
- presence of 100800/100802/100804 (fan, quiet, louver) does not split them
  either: the radiators report all three and the Navizone units report none.

*One account.* Four rooms behind one CozyBox is the whole of the evidence,
and the commands were never tested -- the reporter said as much.

### A zone of a ducted heat pump is matched on its name, not its model id

The API reports the zones of a ducted heat pump as devices of their own. The
ids look like they encode the zone's index rather than a product: one capture
pairs 1505 with `THZONE_0`, 1506 with `THZONE_1`, and so on up. A range
guessed from one household is therefore a range a bigger installation walks
off the end of, which is why the branch matches the `THZONE` prefix on the
device's name instead. It reads the API's own `name` field and not
`customName` -- renaming a zone in the Cozytouch app is a thing people do, and
this has to survive it.

What a zone reports, in that one capture, is two capabilities -- 218 reading
`"0"` and 100014 reading `"255"` -- and no climate capability at all: no
setpoint, nothing to drive. So the branch claims a name, the `ZONE` type, and
an empty `HVACModes`. That last one is the point of mapping it: the
fall-through at the end of `get_model_infos` hands every unmapped model an
`{off, heat}` pair, and that is what made a zone read as a thermostat that
could heat.

The rest is silence. Unmapped, six zones arrived as `Unknown product (1505)`
*and* raised an unmapped-model repair each -- six dialogs asking for a
diagnostics dump about hardware working as designed. `Hub.get_diagnostics`
drops zones from the dump for the same reason. Reported upstream as
gduteil/cozytouch#167.

### The Alfea Extensa S is two devices, and its slots are not products (issue #93)

One household (issue #93, September 2026) runs an Alfea Extensa S Duo, and it
arrives as five devices : 2303 and 2327, both unmapped and both named
`Alfea Extensa S Duo`, plus three slots with ids the table already knew.

The catalogue's `productId` is what separates the two halves, because it names
the slot rather than the product. 2303 carries `productId` 54, the one
`CESA V2 DEFAULT` (1387) sits on -- the connected interface board. 2327 carries
58, shared with `GENERATOR_0` (1391) and `GENERATOR_HEAT_PUMP_0` (1432) -- the
generator. What each reports agrees: 2303 has the whole-appliance readings
(consumption, outside temperature, away mode, error code, serial number) and
2327 the hydraulics (pump hours and starts for heating and hot water, water
pressure, flow and discharge temperature). Neither carries a room setpoint.

The split runs through the catalogue cleanly. Of the 26 Alfea Extensa S ids,
2295-2317 are `productId` 54 and each has its own commercial reference
(024281, 024420 and so on) ; 2326-2328 are `productId` 58 with no reference at
all, three of them, one per range -- S, S Duo, S Duo XL. So the two branches
match contiguous ranges and take their name from `MODEL_CATALOGUE`, which
already held all 26 and is the only place the vendor's spelling should live.

Neither half gets a climate entity. `HVACModesCapabilityId` is empty on both,
which is the point of mapping them at all : the interface reports capability 8,
the default would have read it as an HVAC mode, and its value is `3000` --
neither 0 nor 4, so the entity had no mode it could show. The heating and hot
water controls are on the slots below, and what capability 8 does mean is still
open (asked on issue #93).

Mapping them changes nothing else. Run through `get_capability_infos` with the
capability ids the dump reports, both halves produce the same entity list typed
`HEAT_PUMP` as they did typed `UNKNOWN` -- 22 on the interface once the broken
climate goes, 8 on the generator. What mapping buys is the repair no longer
firing and the name no longer coming from the fall-through.

### 1376 and 1388 were never a Calypso or a Doris

Two of the slots under that appliance were mapped to products they are not.
The catalogue calls 1376 `DHW_0 DEFAULT` and 1388 `TESC_0 DEFAULT`, both with
an empty commercial reference, which is how it writes a firmware slot ; the
Calypso SPLIT VS 270L is 1369 and the Doris range starts at 1556. Every
capture in the corpus's `devices.tsv` (`docs/research/corpus.md`) that carries either id
shows it as `DHW_0` or `TESC_0` and never as a product. They were guesses, and
the sensors they produce -- a hot water tank on 1376, a setpoint and a water
temperature on 1388 -- are what a slot of that name would report.

So both are renamed by role. 1376 keeps the `WATER_HEATER` type and its 31
entities and becomes `Domestic hot water`; nothing about it changes but the
name. 1388 joins 1389 and 1390, the `TESC_1` and `TESC_2` the catalogue lists
beside it, as `Heating circuit (<zone>)` -- named after the zone the way a room
slot is, since the id carries nothing but an index. Its type becomes `ZONE`,
which is the type this repository already has for a circuit that is not a
product, and the snapshot shows it landing on the digest `THZONE_0` has. The
only entity that moves with it is 218, which `ZONE` drops and which is off by
default anyway.

Renaming a device is not free -- the towel rack table says so, and keeps eight
names it would otherwise spell better. The line is that those are spellings of
the right product and these were the wrong product. An owner of an Alfea saw a
Doris in their device list.

### A room slot behind an Alfea is a heating circuit (issue #93)

Model 557 in that household is `ROOM_0` behind the heat pump's interface, and
it arrived as `Air Conditioner (Circuit 1)` for a floor heating circuit. It
reports a cooling setpoint (177), cooling limits (162, 163) and a full cooling
program, so the dump alone could not say whether the firmware is heating-only.
The reporter's screenshots of the app answer it:

- The zone's mode dialog offers **ON / OFF / AUTO** and nothing else -- the
  app's own words are frost protection (Off), heating (On), or heating driven
  by the outside temperature (Auto). No cooling mode, no cooling setpoint.
- The appliance can do floor cooling. The reporter's does not have the part
  installed for it.
- There is no mode for the heat pump itself, only for the circuit and for the
  hot water, which is the other half of why neither 2303 nor 2327 gets a
  climate entity.

So a third master joins the branch, with its own name and its own table :
`ROOM_n` behind an `ALFEA_EXTENSA_S_INTERFACES` id is `Heating circuit
(<zone>)`, typed `THERMOSTAT` -- what it is, a room control for a circuit --
with modes `{0 off, 1 auto, 4 heat}`. Run against the dump's capability ids
the entity list does not move: the same 57, with capability 7 renamed from
`air_conditioner` to `heat` and the device renamed with it. What changes is
the four modes the entity offered and the appliance cannot reach.

The modes are the app's, and capability 166 agrees exactly -- it reads **21**
on this unit, bits off, auto and heat. It is not the table's source, because
166 is the *currently permitted* mask and moves with the season (see the
entry above), but it is what a second Alfea would be read against.

**Cooling is left out of the table on purpose, and that is the ceiling here.**
100022 reads 29 on this unit, which sets the cool bit: the appliance line
supports cooling and this one cannot reach it. Nothing in the dump separates
"has the kit" from "has not", so an owner with the cooling kit gets a heating
circuit that does not offer cooling, and a report saying so is what would
settle it. The two tiles the app draws for this household -- Circuit 1 and
the hot water -- are what the mapping now produces.

### The Alfea Excellia S is the Extensa S with its generator as a slot

Issue gduteil/cozytouch#173 reports an Alfea Excellia S with two heating
circuits, and the dump is the Extensa S of issue #93 with two of its five
devices numbered differently:

| device | slot | modelId | mapped as |
| ------ | ---- | ------: | --------- |
| interface | `CESA V2` | 1691 | `ALFEA EXCELLIA S`, `HEAT_PUMP` |
| generator | `GENERATOR_0` | 1391 | `Generator`, `HEAT_PUMP` |
| circuit 1 | `TESC_0` | 1388 | `Heating circuit (Circuit 1)`, `ZONE` |
| circuit 2 | `TESC_1` | 1389 | `Heating circuit (Circuit 2)`, `ZONE` |
| room | `ROOM_0` | 557 | `Heating circuit (Chambres)`, `THERMOSTAT` |

Two things follow. The interface ids, 1691 and 1692 (`ALFEA EXCELLIA S TRI`),
are catalogue products like the Extensa S ones and join that branch, so
`ALFEA_S_INTERFACES` is what the room slot is now read against -- a `ROOM_n`
behind either line is a heating circuit, with the same OFF / AUTO / HEAT the
app offers. Capability 166 reads **21** on this unit as it did on the Extensa
S, which is that table exactly, and 100022 reads **29** again: the line does
cooling, this installation does not have the kit.

The generator is the difference. The Extensa S reports it as a catalogue id
(2326-2328) and the Excellia S as `GENERATOR_0`, slot 1391, which the
catalogue does not carry -- so it cannot be named off `MODEL_CATALOGUE` the
way that branch does, and gets the literal name `Generator`. One slot, not a
range: 1388-1390 are three because the catalogue lists `TESC_0` to `TESC_2`,
and nothing says how many generators a slot block allows.

**What is left open is capability 109.** The reporter reads it as an ambient
temperature on the two circuit slots -- 23.07 and 22.01 against a room at
22.69 -- where the table names it `boiler_water_temperature`, and asks for the
gate 116 has. The dump was taken in September with the heating off, when a
circuit's water and the room it heats read the same, so it does not separate
the two readings. The table is left alone until a winter dump says which it
is; a reading of 45 on a circuit would settle it in one line.

### The two app tiles are five devices, and one of them is a pair

Worth writing down, because it reads as a bug. The app draws two tiles and the
API reports five devices, split by zone:

| device | zone | zoneType |
| ------ | ---- | -------- |
| 2303 interface, 2327 generator, 1376 `DHW_0` | `zoneTechnique` | 2 |
| 1388 `TESC_0` | Circuit 1 | 29 |
| 557 `ROOM_0` | Circuit 1 | 1 |

`TESC_0` carries the tag `iothubChildrenIds: ROOM_0`, so the circuit slot and
the room slot are two halves of one tile. `TESC_0` is typed `ZONE`, which is
not offered when adding devices, so what an owner picks from is the room slot
and the hot water -- the two tiles -- plus the two technical halves the app
keeps in its settings.

## What classifies a device is `productId`, not the model id

Every branch in `model.py` that tests a model id range against the device tree
-- `557 <= modelId <= 561`, `1734-1737`, `TESC_SLOTS`, `GENERATOR_SLOT`, the
two `ALFEA_*_INTERFACES` -- is a reconstruction of a field the API already
sends and `magellan/client.py` already stores. The Android app reads that field and
nothing else.

`GacomaDeviceFactory.createDevice` (decompiled; `docs/research/methods.md`) takes the
device's `productId`, maps it to a `ProductType`, does the same for the parent
named by `masterDeviceId`, and picks a class from the *pair* :

    (ROOM, CESA_V2_MAIN_COMPONENT)     -> CesaV2Room
    (ROOM, AIR_CONDITIONER)            -> AirConditionerRoom
    (ROOM, ZONI_CLIM_HUB | NAVI_HUB)   -> TransverseRoom
    (ROOM, SPLIT_3S_HUB)               -> Split3SRoom
    (DHW,  CESA_V2_MAIN_COMPONENT)     -> CesaV2DHW
    (DHW,  no parent at all)           -> CethiV5

So the question a room slot poses is not what kind of link `masterDeviceId` is.
It is what the parent's `ProductType` is, and the pair answers.

`ProductType` is an enum of about twenty members, each holding the `productId`
values it covers. The ones this integration meets :

| ProductType | productId |
| ----------- | --------- |
| `ROOM` | 26-30 and 97-111 |
| `AIR_CONDITIONER_UI` | 31-40 |
| `TH_ZONE` | 65-94 |
| `CESA_V2_MAIN_COMPONENT` | 54 |
| `CESA_V2_GENERATOR` | 58-61 |
| `DHW` | 47, 62 |
| `AIR_CONDITIONER` | 25 |
| `NAVI_HUB`, `ZONI_CLIM_HUB`, `SPLIT_3S_HUB`, `S_HUB` | 63, 96, 95, 98 |
| `DISCOVER_MASTER` | 6, 44, 112, 113 |
| `HDG2`, `DARWIN_BOILER`, `TD1`, `BD0`, `HE3Z` | 7, 4, 53, 41, 64 |

The Navizone capture (`scripts/test_ha/navizone.json`) shows the field
arriving per device, beside two more the setup view sends : 1758 is
`productId` 96 with `modelFamily` `Air_Conditioning`, its rooms are 26, 27, 28,
and its zones 65, 66, 67. `API_DECLARED_FIELDS` in `magellan/client.py` already keeps
`longName`, `modelFamily` and `productRange` -- the comment above it says
"carried to the diagnostics dump, read by nothing", and that is exactly what
happened. `productId` is not even in the list.

What the ranges settle, read against what the branches say today : `ROOM` runs
to `productId` 111, which is `ROOM_19`, where the branches stop at `ROOM_8` ;
`TH_ZONE` is a `productId` range, not the name test `get_model_infos` does ;
and `CESA_V2_MAIN_COMPONENT` / `CESA_V2_GENERATOR` are one fact each, where the
table carries `ALFEA_EXTENSA_S_INTERFACES`, `ALFEA_EXCELLIA_S_INTERFACES`,
`ALFEA_EXTENSA_S_GENERATORS` and `GENERATOR_SLOT` to say the same thing in two
encodings.

What it does not settle. The modes, the flags and the commercial name stay
ours : `ProductType` says what part a device is, never what it can do, and the
app's own classes carry the behaviour. Two `productId` values this
integration maps have no `ProductType` at all : 55-57, the `TESC` heating
circuits, and 0, which the CozyBox carries -- `fromProductId` falls through to
`UNKNOWN` and the app builds a `GacomaUnknownDevice`, so the app classifies
less than the table does, and the table's answer for those two is not a
reconstruction of anything. `longName` is not a substitute -- the
capture has it as `---` on the three zone devices, so `productId` is the field
to read. What a live CozyBox account sends is
unknown until somebody dumps one, so the id set that names it stays.

### The fall-through derives, and the table stays the override layer

`derive()` in `model.py` is that reading turned on, in the one place it cannot
regress anything : the `else` at the end of `get_model_infos`, reached only by
a model id no branch names. A mapped id is answered by its branch exactly as
before, whatever the device declares, which is what keeps the deliberate
suppressions -- `ecoModeAvailable` False on 557-561 among them -- out of reach
of a number on the wire. `tests/test_derivation.py` pins that order first.

It reads three things, in that order : the `productId` against the ranges
above, the parent's `productId` where the first said `ROOM`, and `modelFamily`
where Atlantic assigned no `productId` at all. A room whose parent is not on
the account stays UNKNOWN rather than being guessed at, since guessing is what
handed every unmapped room to the air conditioner branch.

`modelFamily` is an enum of the vendor's own, `ModelFamily.java`, and its
thirteen members are the other axis: `productId` says which part of an
appliance a device is, `modelFamily` says what it heats or cools. All thirteen
are in the table except `Heat_Interface_Unit` and `Double_Flow_Ventilation`,
which nothing here is. The order between the two signals is not arbitrary --
the Navizone sends `Air_Conditioning`, the installation it fronts, and is a
hub; reading the family first would turn every gateway into a climate entity.

Measured over the catalogue: 234 model ids typed before, 1184 after -- 360
towel racks, 183 heat pumps, 165 boilers, 99 thermostats, 96 water heaters.
The five mode tables the mapped ids use are the five this lookup returns, so
the modes come with the type rather than needing a branch of their own.

It names the device too. `hub.py` registers a device under `modelInfos.name`,
so hardware the catalogue does not list read as `Unknown product (1234)` in
Home Assistant -- for a working appliance. A derived room is now named the way
a mapped one is, from the zone the account gives it and otherwise from the
vendor's own index (`productId` 101 is `ROOM_9`), and anything else falls back
to the `longName` the setup view sends, then `customName`. `longName` comes
first because the vendor sends `---` in it for zone devices, which is read as
nothing.

The dump follows: `isMapped` now reports what the *table* names, not what the
device declares, because a dump is read to find what the table does not have.
The repair goes quiet for a derived device, which is the point -- it existed
because the classification was keyed on the wrong field.

### The device answers first, and twenty-seven ids correct it

The derivation started as the fall-through and is now the whole of it. Every
branch is gone : `model.py` holds one `elif`, for the zone recognised by its
name, and what is left is data.

    model_product_ids.py   168 runs, modelId -> productId, generated
    PRODUCT_TYPES          the vendor's ranges, from ProductType.java
    DERIVED_TYPES          what each of those is, and the modes that go with it
    OVERRIDES              27 ids the device gets wrong or cannot say
    MODEL_NAMES            6 names the catalogue does not carry

627 lines deleted, 227 added. The 27 were not chosen : each is the measured
difference between what the branch answered and what the device declares, so
the set is the honest size of what this project knew that the API does not
say. Four shapes account for all of them -- ids the vendor assigns no
productId (the Naema 3s, the TESC circuits, the CozyBox badges), the two Alfea
3s whose modes sit on capabilities 1 and 2, the LINEO volumes with no prog
mode, and the Naviclim box, which the catalogue calls an air conditioner
because it drives one.

Equivalence was checked id by id against the branches, not by the snapshots
alone : of the 234 models the table mapped, **every one answers identically**
apart from the name. 950 that answered UNKNOWN now answer.

Two things the branches did that the data does now. A room behind a CozyBox is
a radiator because the box sends `modelFamily` `Connectivity_Box` (issue
#172), not because four badges are listed here -- a fifth needs no code. And
`productId` 0 is read as absent rather than as a value, since that is what the
vendor leaves on a model it assigns no type.

The names were the one deliberate loss. 91 models took the catalogue's string
in place of one written here, which is louder -- `ASAMA CONNECTE II 0500W BLC`
for `Asama Connecté II 500W BLC` -- and more precise: three Aeromax SPLIT 3
volumes shared one name here where the catalogue names each. A device rename
changes what Home Assistant displays and nothing else; the unique ids are
keyed on the capability id.

### A room is a room, and the CozyBox stops being a special case

`557-561` was answered as a radiator behind a CozyBox and an air conditioner
behind anything else, from the one account that had each. Nothing a slot
reports separates them, and this was measured three ways: 100022 reads 415 on
both, the ventilation ids 100800/100802/100804 are reported by the radiators
and not by a Navizone's air conditioners, and 153 -- the heating element -- is
reported by both. A cooling setpoint does not split them either: every 557 in
the corpus reports 177.

The vendor's own client does not try. `GacomaDeviceFactory` builds one
`TransverseRoom` for every room behind a gateway, whatever it drives, and that
class is a superset of the air conditioner one -- same ventilation and
temperature features, plus air mixing, hot water, prog assistant and settings.
The capabilities decide what the screen offers.

So `CozytouchDeviceType.ROOM` is one type for the lot, `capability.py` gains a
room branch that is the union of the two it replaces with every id asked for
rather than assumed, and the entity reads `room` where it read `heat` or
`air_conditioner`. The Alfea interface stays the exception: its slots are
heating circuits and its `productId` says so.

What this buys is not tidiness. The CozyBox sends `productId` 63, the same as
the HUB Cozytouch above it and the same `Connectivity_Box` family, so taking
its product id would have turned issue #172's radiators back into air
conditioners -- the box was unusable as data for exactly as long as it decided
something. It decides nothing now, so 2447-2450 are read like any other
gateway and their overrides are gone.

The weekly program capabilities lose their per-type names at the same time.
196-209 were `prog_01_z1` to `prog_14_z2` by default and `prog_heating_monday`
to `prog_cooling_sunday` on an air conditioner; the vendor's app calls the two
blocks Heating and Cooling, so the second naming is simply the true one and is
now everyone's. A radiator never shows the cooling week -- no capture has one
reporting 203-209.

The device name follows: `Radiator (Chambre)` and `Air Conditioner (Chambre)`
both become `Room (Chambre)`. A rename changes what Home Assistant displays
and nothing else, since the unique ids are keyed on the capability id.

### A room driven by an electric heater is no air conditioner (issue #190)

The room above was given the air conditioner's flags because nothing it
reported told the two apart -- which stopped being true the day 103026 was
named (*103026 says what drives a room*, below). Issue #190 (a Sauter
OROSI 2), its comment (Sauter Taluha) and gduteil/cozytouch#205 (an Adélis
towel rail) are one complaint : a radiator with a cool mode, a fan, a swing
switch, a quiet switch and a cooling setpoint, none of which the Cozytouch
app shows for it.

What each room reports, read off the public captures :

| capture | `thermal_generator` 103026 | `ventilation_controls_available` 100004 | `system_operating_mode` 166 |
| ------- | -- | -- | -- |
| Taluha radiators behind a CozyBox (gduteil#172) | 128 | 1 | 17 |
| Fujitsu splits behind a HUB Cozytouch 1457 (#61) | 8 | 197 | 411 |
| Navizone rooms (`navizone.json`) | 8 | 0 | 9 |
| Takao M3 behind a Naviclim (gduteil#1, #12, 2024) | absent | 9 | 411 |

So a room whose 103026 names electric heaters and nothing else -- 16, 32, 64,
128, 256 or a sum of them -- is read in `apply_capabilities` as having no
compressor, fan or louver : its modes are cut to off and heat, `fanModes` and
`swingModes` go, and `quietModeAvailable`, `swingModeAvailable` and
`coolingAvailable` are false. The last three gate the `quiet_mode` (100802),
`swing_mode` (100804) and `target_cool_temperature` (177) rows through
`needs_flag`, and the climate's cooling wiring. Measured on the #172 room :
those five things go and nothing else moves.

Two signals were tried first and dropped.

*The gateway.* The CozyBox and the HUB Cozytouch send the same `productId`
(63) and the same family, so only the box's model id would separate them --
and the separation is false anyway : Atlantic sells the CozyBox for its
Murao and Takao air conditioners as well as for radiators, towel rails and
floor heaters. A room behind one is whatever the room is.

*100004.* The splits of #61 set the two blade bits there and the radiators
do not, which looked like the swing's own switch. The Takao rooms read 9 --
no blade bit -- and have a swing their owner drives (gduteil#1). It would
have removed a working control.

166 does separate radiator from split in the table, but it is the mode
*currently* permitted and moves with the season (9 under a Navizone summer
lock), which is why the mode list was never built from it.

Limits. One account's rooms are the whole of the radiator evidence, all four
reading 128 ; 16, 32, 64 and 256 are taken because the catalogue lists them
beside it, not because a room was seen with one. 2 and 4 -- an air-to-water
heat pump, a boiler -- are left alone : no room behind one has been seen
reporting 103026, and what such a room offers is not known. A room that
reports no 103026 keeps today's answer, which covers the 2024 Takao captures
and anything older. Nothing here was checked on hardware : the maintainer's
rooms read 8, and the change was seen in a test Home Assistant against the
#172 values.

### The powerful mode goes too, and the room's boost is 104044

The #190 reporter sent their dump once 2026.11.2 had the change above : an
OROSI 2 1000W behind a CozyBox, its room reading 103026 = 16, the plain
panel heater -- the first room seen with one of the bits the entry above
took from the catalogue alone. Everything listed there was gone.

One air conditioner control was left : `powerful_mode` (100505), on by
default, and the climate's boost preset, which a room wires to the same id.
It is the split's Powerful run. Neither radiator room offers it :
`ventilation_controls_available` (100004) reads 1 on #172's and on #190's,
without the `powerful_mode` bit (8) the Takao rooms set at 9. So a heated
room drops both, through `powerfulModeAvailable`, the same way it drops the
swing and the quiet mode.

A radiator's own boost is `boost_mode` (104044), reported by both rooms and
already a switch ; it stays. The climate's boost preset is not rewired to it
: nothing shows what writing 104044 does without its duration (103115), and
the switch is what the app's boost is until it does.

100004 decides nothing here, for the reason the entry above dropped it :
the Fujitsu splits of #61 read 197, without bit 8 either, and nobody has
said whether their app offers Powerful.

### The dump carries every device, the config flow still chooses (issue #110)

A zone was left out of both the dump and the device list on one argument: a
dump is read to find hardware that has to be mapped, and a zone is not
hardware -- it reports two ids that resolve to nothing, one of them declined
on purpose, which reads exactly like work to do.

That was right about a zone of a ducted heat pump and wrong about everything
else typed the same way. The `TESC` heating circuits of an Alfea are typed
`ZONE` too, and one of them reports a setpoint (19) and the temperature of its
own circuit (109) -- a device with something to say. Issue #110 is a household
with two circuits where only one has a room slot beside it: the other was
invisible in the device list, invisible in the dump, and therefore invisible
in the report they were asked to send, so nobody could find out what it was.

So the dump lists every device the account has. It creates no entity and costs
nothing; what it buys is that a device nobody can explain can at least be
looked at. The config flow keeps its own filter, which is a different
question -- adding a zone still makes a device with an empty page behind it.

### A circuit that holds its own setpoint is a device (issue #110)

The dump above answered the question it was written to make askable. The two
hidden devices are `TESC` slots, 1388 and 1389, and the account has one of
each kind : 1388 shares its circuit with a room slot, 1389 is alone.

Capability 106000 tells them apart, and so does the setpoint :

| circuit | a room slot for it | 106000 | setpoint |
| ------- | ------------------ | ------ | -------- |
| issue #110, `Chambres` | yes | 1 | 0.0 |
| issue #110, `Pièces de vie` | no | 0 | 20.0 |
| issue #93, `Circuit 1` | yes | 1 | 0.0 |
| gduteil i63, c88, c125 | yes | 1 | — |
| gduteil i142 | no | 0 | — |

Seven circuits over five accounts, no counter-example, and two signals that
agree without being the same signal: a circuit reads 0 for its own setpoint
exactly when something else holds it. So 106000 is named
`circuit_driven_by_room`, and a `TESC` reading 0 there is retyped from `ZONE`
to `THERMOSTAT` -- which is to say, offered as a device, since the config flow
filters on `ZONE` and nothing else.

*Overturned by issue #219* : the setpoint half was wrong (c88 read 20.0 with
106000 at 1), and every circuit is now offered. See *Every heating circuit is
a device*, below.

The name is ours. The vendor's app has no capability 106000 in its enum and no
`ProductType` covering 55-57 at all, so it neither confirms nor contradicts
this; it builds an unknown device for these circuits and never polls them. The
row is `DIAG` and off by default for that reason: it is read to decide what
the device *is*, and it is nobody's control.

What the circuit gets is two readings -- its setpoint and the temperature of
its own water -- and no climate entity, since it reports no mode capability.
Read-only: capability 19 is typed as a temperature, and nothing shows it can
be written.

A device with no capabilities yet stays `ZONE`. That is the state between
setup and the first poll, and a device offered on the strength of nothing is
worse than one offered a poll later.

### Every heating circuit is a device, driven by a room or not (issue #219)

The entry above kept a circuit a room drives (106000 = 1) out of the device
list, as the room's double, on the reading that such a circuit holds 0 as its
setpoint. Issue #219 is an Alfea Excellia S (1691) whose room-driven circuit
reads 19 = 29.57, then 24.6, then 20.5, each matching the setpoint the heat
pump's own display showed at the time, while the room's setpoint stayed at
20.5. The reporter runs Smart Adapt, so 19 there is the water-law flow
setpoint the heat pump works out -- not a room temperature, and on no room
slot. They want it for the heat pump's COP against the water asked for.

The corpus already said as much and nobody looked. Every captured circuit,
read again for this :

| circuit | 106000 | 19 | 109 |
| ------- | ------ | -- | --- |
| issue #110, `Chambres` | 1 | 0.0 | 23.07 |
| issue #93 | 1 | 0.0 | 22.49 |
| gduteil i63 | 1 | 0.0 | 27.48 |
| gduteil c125 | 1 | 0.0 | 23.65 |
| gduteil c88 | 1 | 20.0 | 31.09 |
| issue #219 | 1 | 29.57 | 30.75 |
| issue #110, `Pièces de vie` | 0 | 20.0 | 22.28 |
| gduteil i142 | 0 | 20.0 | 26.49 |

So "0 exactly when something else holds it" was false at c88 already, and
the double was never one : 109, the circuit's own water temperature, is real
on all eight and reported by no room. What 19 reads at 0 is most likely a
circuit with nothing asked of it ; no capture pairs the two to say so.

So a `TESC` circuit is a device as soon as it reports anything, and 106000
decides nothing. Offered is not added : the config flow still asks, so an
existing install gains an entry in the list and no entity. A circuit added
gets 19 and 109 as read-only temperatures and no climate, as above.

Gating on 19 not being 0, as the issue suggests, was not taken : a circuit
with nothing asked of it reads 0, and the device would come and go with the
hour it was polled.

The vendor's catalogue says the same in its own words, and had all along :
19 is `TESC1_NrjFlowSetpointRequest`, *"the NRJ flow setpoint in circuit
1"*, read-only (`accessType` 3) ; 109 is `GENERATOR_WaterOut1`, the flow
water temperature. And 106000 is `TESC_RoomPresent`, *"the number of Room
managed in the Heating Circuit"*, unit `nb` -- a count, not the flag the
row read it as. Every capture has it at 0 or 1, so nothing displayed was
wrong yet ; a circuit managing two rooms would have read as off. The row is
now `circuit_room_count`, an integer, still a diagnostic and off by
default. Being a new platform, it is a new entity : the old binary sensor
is left behind in the registry, disabled, as it was.

The circuit is renamed `Water circuit` while it is here. Offered beside the
room slot that drives it, it would have carried the same name -- the dump
reads `Heating circuit (#1)` on both, since a room behind an Alfea is
already called that. The room is the circuit's control and the one people
have on their dashboards, so it keeps the name ; the circuit is the water
side, which is what it reports. Renaming changes only what is displayed,
for the one circuit already added anywhere (#110's `Pièces de vie`) ; the
unique ids do not move.

The reporter's dump (2026-11-13, integration 2026.11.2) shows the circuit
the way this change finds it : `TESC_0` reading 19 = 29.66, 109 = 28.82,
106000 = 1, typed `ZONE`, and absent from the entry's devices. Their app
draws two tiles, the room (`chauffage`, setpoint and ambient, BASIC / PROG)
and the water heater, and nothing for the circuit -- so read-only is what
the app offers too, which is nothing.

Limits. That 19 reads 0 for want of demand is inferred, not measured.
Nothing here was checked on hardware : the maintainer has no heat pump.

## `custom_components/cozytouch_cloud/magellan/climate.py`

### A capability with no value reads as unknown (issue #252)

A Naema 2 Duo 35 (model 64) reports 7, 86, 184 and 107106 with `value:
null`, while the temperatures beside them keep updating. The climate cast
7 with `int()` on every poll, so each update raised a TypeError and the
entity stayed at what it was built with -- off, basic -- while the app
showed the boiler heating on its programme. The switches read the same
nulls as off, which the app contradicts.

So the climate reads every capability it wired up through `_read`, which
gives None for a null : the mode and the programme preset go unknown, the
setpoint and the room temperature too, and the next poll that carries a
value sets them again. A null activity, eco or boost flag leaves the preset
as it was rather than claiming "none". The switches report unknown instead
of off.

Only the reading changes. Why that unit sends nulls is another question :
it is one of the devices the app drives over Overkiz (*The dump marks a
device driven over Overkiz by its `deviceUrl`*).

### The mode list is the model's table, narrowed by what the unit reports

A model's `HVACModes` is the product *line*'s table, and two units off one
line differ : the Alfea Extensa S of issue #93 is sold with a cooling kit and
without, under the same model id. So `narrowed_modes()` intersects the
table with capability 100022, `supportedSystemOperatingMode`, before the
entity declares its modes.

The masks come from `HVAC_MODE_MASKS` in `capability_table.py`, derived from
the two tables already there (`_SERVICE_VALUES` maps a mode value to a name,
`_HVAC_MODE_BITS` a name to a mask) rather than written out a third time.
`auto` owns two bits, 1 and 2, which is why the test matches the vendor app's
`mask & value != 0` and not `== mask` -- 411 and 415 are the same set of
modes.

Three things it deliberately does not do.

*It reads 100022, not 166.* 166 is the same space and the same encoding, and
it is what the app actually greys by -- on the issue #93 unit it reads 21
where 100022 reads 29, and 21 is exactly the ON / OFF / AUTO the app draws.
But 166 is the *currently permitted* mask and moves with the season : a
Navizone air conditioner reads 9 = {off, cool} under a summer lock. The mode
list is built once in `__init__`, so narrowing by 166 would make `heat`
disappear from Home Assistant in July and take every automation naming it
with it. Following 166 is possible, but it means recomputing the list on each
poll and living with a mode list that moves -- a bigger change than this one,
and one nobody has asked for.

*It only removes.* A mode the model table does not declare is never added,
whatever the mask says.

The bit table is the vendor app's, and bit 7 is the one measured against real
hardware. `hub-navizone-2026-08.json` -- three room air conditioners behind a
Navizone -- reads `100022 = 285`, the only reading in the corpus with bit 7
clear where every other 557-561 reads 411 or 415. Their owner's app offers
five modes: arret general, chauffage, froid, auto, deshumidification. Five,
and no fan. So the narrowing removes exactly the sixth mode the entity was
offering and the hardware cannot do.

What the app does have is **brassage**, and it is a separate option rather
than a mode -- capabilities 102004 / 102021, household-wide across the three
rooms. Reading it as `HVACMode.FAN_ONLY` is what the model table was doing,
and it is the wrong control in the wrong place: a mode the unit switches to,
where the app has an option it leaves running underneath whatever mode is
selected.

*It never empties the list.* A mask of 0 -- which is also what
`get_capability_value` answers by default for a device that does not report
the capability -- or a mask that matches nothing leaves the table alone. A
climate entity with no mode at all is broken in Home Assistant, which is
worse than one offering a mode that does nothing. A mode value no bit names
(5 emergency heat, 6 pre-cooling, 9 sleep) is kept for the same reason.

### A setpoint under the programme reads back once, after both writes

Typing a setpoint while a room follows its programme takes two writes : the
override (51, and 53 rewritten to itself), then the setpoint. The setpoint
path used to reach the override through `async_set_preset_mode`, which ends
with its own `async_request_refresh()` -- so the hub read the cloud between
the two writes, while it still held the programme's setpoint.

Seen on a Navizone room on 2026-10-03, programme at 24, setpoint typed at 23.
The dial showed 23 (the frontend's own guess), then the state came back as
override at 24 (21:50:51), then override at 23 (21:51:03). Twelve seconds is
Home Assistant's debouncer : the first refresh runs at once, and the second,
asked for right after the setpoint write, waits out the ten-second cooldown.
Nothing was wrong on the cloud side ; the read was early.

So a change is read back once, after its last write : `Hub.write` takes
every step of it and asks for the one refresh, for a setpoint as for a
preset. `tests/test_write_execution.py` pins that.

### A setpoint under the programme is written in the app's order

The thermostat used to start the override as 158 rewritten to itself, then
157, with the setpoint after. That held on the Navizone. On a Sauter room
behind a CozyBox (model 1734, issue #237, 2026-12-03) the thermostat set
157 to 1, and the room put it back to 0 six seconds later : 159 never left
0, and the app showed the programme with the new setpoint, no override.
The same reporter's dump of the app doing it (model 561, 2026-12-02) shows
157 at 1, then 40, then 158 with a duration, about fifteen seconds in all,
and that override held with 159 counting down. A 158 written before 157,
or written with the value it already holds, starts no countdown there.
Whether the app's own 360 matters, against our rewrite of the current
value, is not known.

So `writes.setpoint` answers it in the app's order, and both the thermostat
and the room's setpoint number go through it. The number used to write 40
alone, which the programme took back at its next slot ; rows 40 and 177 now
carry the programme's ids (`_ROOM_PROGRAMME`), and the thermostat's come
from `_wire_program` -- the hub holds none of its own. The `override`
preset writes 157 then 158 for the same reason. Whether the Navizone takes
the new order is unchecked at the time of writing.

Each of the three is tried twice, and a second failure stops the
sequence. The reporter's next test (2026.12.2b237, 2026-12-04) lost the
override to one network timeout on the 157 POST : the room put 157 back
to 0, and the next try saw it still at 1 and wrote 40 alone. The Android
app 3.35.0 does the same three writes through `IDerogationFeature`, each
`.retry(1)` and chained with `concatWith`, so an error past the retry
ends the chain. Its order there is 158, 157, then the setpoint -- not the
order its own traffic showed in the dump. No Java caller reaches that
method, and the room screens are Flutter, whose compiled code was not
read, so the order stays the one measured. Carrying on past a failure,
as a preset change does, was the other option : it would write a setpoint
into a programme that never left, which the app does not do.

### "none" and "basic" are one preset, and "none" leaves the programme

Both mean manual : `none` came with activity, eco and boost, `basic` with
the programme. A heater reporting activity and a programme -- Sauter Malao
Auto and Ipala behind a CozyBox, issue #237 -- was offered both, and neither
worked. `none` cleared activity, eco and boost but never wrote the programme
to 0, so the heater stayed on it ; `basic` did write it, but a programme at 0
reads back as `none` whenever `none` is listed, so it was never shown.

So `none` now writes the programme and its override to 0 as well -- and so
does `activity`, which the beta showed doing nothing from `prog` : a
programme at 1 reads back as `prog` whatever activity says. And
`basic` is offered only where `none` is not -- a device with a programme and
nothing else, which keeps its name and its `schedule_stopped` trigger. On the
others that trigger is no longer offered ; it could not fire there anyway.

### Leaving an override writes 157 alone

Every preset but `override` used to write 159 (the override's remaining
minutes) to 0 before 157. The catalogue gives 159 `accessType` 3, read and
refresh, no write, and the Sauter rooms of issue #237 (model 560, CozyBox
2447) answered 403 to it twelve times out of twelve on 2026-12-02, while the
writes around it went through. The error toast came from that one refusal.
157 at 0 is what ends the override ; 159 is the device's to count down.

### A preset change writes every capability, even past a refusal

A preset can take five writes, each its own execution, and the first one
refused used to raise with the rest unsent : a heater
asked to leave its programme could end with activity off and the programme
still running. So each write is attempted, the first refusal is raised once
they all have been -- as the absence does across devices -- and the preset
reads back from the cloud whatever happened.

### The temperatures go under the names the running release reads

Home Assistant 2026.11 moved the climate temperatures to `native_*` names :
`native_current_temperature`, `native_target_temperature`,
`_attr_native_temperature_unit`. A class that still provides the old ones
keeps working through a shim that logs, at import, that it stops in 2027.11
-- seen on a live 2026.11.1 install (2026-11-10), with the `temperature_unit`
write reported on top. 2026.8.3 has no `native_*` name on `ClimateEntity` at
all, and the floor `hacs.json` declares is older still, so a straight rename
would have the floor read no temperature.

`_NATIVE_TEMPERATURES` reads `ClimateEntity` for the native property and the
class declares one set or the other, never both, because the shim reads the
native names first and two sets would leave the old ones as code nothing
reads. The unit moves from `__init__` to the class body : writing
`_attr_temperature_unit` on an instance is what the 2026.11 setter reports,
whatever the class declares. The branch goes when the floor reaches 2026.11.
`tests/test_climate_temperatures.py` pins both sides on whichever release the
job installed.

The Overkiz zone, written after, declared the old names and logged the
three warnings on 2026.12.1 (issue #270, release 2026.12.4) -- on an
account with no Overkiz device, since the warning is logged when the class
is defined, not when a zone is built. It picks its names the same way, and
`tests/test_climate_temperatures.py` holds both classes.

## `custom_components/cozytouch_cloud/magellan/select.py`

### A select the device sends empty reads unknown (issue #229)

An Alfea Excellia Duo AI (model 73) lists 86 and 87 in its capabilities with
`value: null`, both dumps of #229 and #231. `int(None)` raised a `TypeError`
the select caught only as `ValueError`, so the hot-water mode select threw on
every poll, 47 times in 43 minutes in the reporter's log. It now reads as no
option, as a value outside the list already did, rather than keeping the
first option it was built with. Why the device sends the id empty is not
known ; nothing is written to it on that account.

### The air-circulation duration is a select on the device's own grid

Capability 102021 was a free number bounded 15-300, and the vendor app never
offers it that way: its picker (seen 2026-08-29 on a room AC) runs 00:15,
00:30, 00:45 … 05:00 -- every quarter hour and nothing between, 16 or 17
minutes not enterable. The grid is not the app's invention either: the
device itself declares it, 102025 the minimum (15), 102026 the maximum
(300), 102022 the step (15), which the corpus reads on every model that
reports the duration at all (557-559).

A number entity cannot promise that grid -- Home Assistant validates a
typed value against the bounds but not against the step -- so a value the
hardware would refuse (or worse, silently round) was one keystroke away.
`CozytouchDurationSelect` builds its options from the three grid
capabilities read live, falling back to the mapping's constants for a
device that reports the duration without its grid, and shows them the way
the app does (`HH:MM`). A reported value off the grid reads as unknown
rather than snapping to a neighbour, since a snap would misreport what the
device said. The grid capabilities stay exposed as diag entities, disabled
by default (see the entry that hid them).

The entity moves platform (number → select), so its unique_id changes and
an existing install keeps an orphan number entity to delete by hand --
same trade as every promotion, taken for the same reason: the old shape
accepted writes the hardware never did.

## What a catalogue name is worth as evidence

### `# catalogue only`, and why two thirds of the table carries it

`GET /magellan/productmodels/models/{id}` names roughly 1500 model ids, and
`model_catalogue.py` is that scrape. It was added so an unmapped device would
read as its own product rather than `Unknown product (1234)`, and it decided
nothing else -- an id in it and nowhere else stayed typed UNKNOWN.

Reading it a second way turned out to be worth more. A product line in that
catalogue is a grid the vendor fills in one figure at a time: a volume, a
coil, a finish, a brand badge, a country. `RIVA 5 ETROIT 0300W CARBONE` sits
beside the `RIVA 5 ETROIT 1300W BLC` somebody captured; `TD 200 VS ATE 1200M
TYB V5S SERP` is the tank of `TD 200 VS ATE 1200M TYB V5S` with a coil in it.
Where the rest of a line was captured, the empty cells are the same appliance,
and the branch body those captures produced is the answer for all of them.

That is how 131 of the 203 mapped ids got here. Each is marked
`# catalogue only` in `model.py`, or sits in a table whose own comment says
the whole body is catalogue-sourced.

**What the marker promises, and what it does not.** A catalogue name is
evidence of identity, never of behaviour. So a marked id may claim exactly
what its captured sibling claims -- the name, the type and the modes -- and a
test asserts that field by field. It may not carry a flag of its own, because
a flag is a statement about what hardware does and nothing here has watched
this hardware do anything. Two cases where that line was drawn against the
temptation: the Lineo volumes inherit 1957's heating modes with `prog`
missing rather than the generic three, and `LORIA 3 DUO 2C R32` was left
unmapped because `2C` is a second circuit and its sibling declares
`currentTemperatureAvailableZ2 = False`.

**What it costs.** Mapping a model is what stops the unmapped-model repair
asking its owner for a diagnostics dump. Every id taken this way is a dump
that will now never arrive. That trade is worth making for a finish or a
badge, where the guess is nearly free and the alternative is a dialog
nagging somebody about a radiator that works; it is not worth making across a
generation or a power rating, which is why the `Alfea Extensa Duo AI UE`
variants and `NAIA 2 micro 25 G20/G25` are still unmapped and a test pins
them that way.

## The capability-only derivation (tried, and dropped)

### `derive.py` existed for one release, and the dump carries its inputs now

The vendor's app is not updated when a model ships, which means it cannot
work the way `model.py` does. Decompiling it (August 2026) showed how it
does work : it has no `modelId` table at all — it displays the `longName` /
`modelFamily` the server sends — and every feature the UI offers is derived
from the capabilities the device reports. `derive.py` was that derivation
rebuilt on our side, printed in the dump as a shadow next to the declared
table (`derived` / `declaredVsDerived` in each device's `model` block).

Nothing ever wired entities from it, because the evidence covers a handful
of device families and the table carries *deliberate* suppressions the
derivation would undo — 557-561 report capability 100507 and the vendor app
still offers no eco mode for them, which is why `ecoModeAvailable` is False
there.

It was removed (August 2026, one release after it landed) rather than kept
as a read-only shadow : a derivation nothing acts on is a second mapping to
maintain, and every conclusion it printed can be recomputed offline from a
dump that carries the raw inputs. So the dump carries exactly those instead
— every capability id with its value, and the API's identity fields
(`customName`, added to `API_DECLARED_FIELDS` for this ; `longName`,
`modelFamily`, `masterDeviceId`, `isAvailable`). A future switch-over would
start from the evidence below and the dumps on the tracker, with the table
kept as the override layer for exactly those suppressions.

The entries below are what the derivation rested on ; they stay because
they document what the capabilities *mean*, which outlives the module that
read them.

### `HVAC_MODE_BITS` : capability 100022 is a bitmask over the mode values

Measured against the corpus of captures : the units that report
`100022 = 411` (bits 0,1,3,4,7,8) are the ones whose `HVACModes` table
reads {0 off, 1 auto, 3 cool, 4 heat, 7 fan_only, 8 dry} — the exact same
set — and the heating-only boilers and heat pumps (1382, 1444) read `17`
(bits 0,4) against their {0 off, 4 heat}. Two independent matches, no
counter-example seen.

166 (`systemOperatingMode`) carries masks in the same space that *shrink*
while 100022 holds steady — one capture reads `166 = 9` {off, cool} on a
unit whose 100022 says {off, cool, heat, dry, auto}, mid-summer, so 166 is
the modes *currently permitted* (a seasonal lock) against 100022's
*supported*. The derivation read only 100022 ; if the vendor app turns out
to grey modes by 166, reflecting that is a climate-entity question, not a
mapping one.

**Bit 2 was the open question and is now answered: it is part of `auto`.**
The vendor's Android app gives its HVAC enum a mask of **6** for `auto` —
bits 1 and 2 — and matches a member when *any* bit of its mask is set. So
411 and 415 are the same set of modes, 285 has no unexplained bit, and
nothing on the wire needs a name it does not have. `_HVAC_MODE_BITS` is
that enum; every value in the capture corpus decodes with no bit left
over.

### What a rename costs here, and what it does not

Every entity's unique id is `f"{DOMAIN}_{subentry_id}_{capabilityId}"` --
keyed on the capability id, never on the name. So renaming one renames what
Home Assistant displays and nothing else : the registry entry, the
entity_id and the recorded history all survive, and an automation naming
the entity_id keeps working.

The wart is that the entity_id keeps the slug it was created from. Somebody
whose sensor was called `flame` in 2026 keeps `sensor.…_flamme` showing
"Chauffe". Renaming entity_ids would fix the cosmetics and break every
automation that names one, which is the trade nobody wants.

**Changing a capability's *type* is a different matter.** The registry is
keyed on the platform as well as the unique id, so an id that moves from
`number` to `sensor` does not reuse its entry : a new one is created and
the old one stays behind, unavailable, forever. Capability 312 did exactly
that, which is what migration 2.3 is for.

### Seventeen names the iOS list got wrong

The mapping's names came from an extraction of the iOS app. The Android
enum (`Capabilities`, app 3.31.0) disagrees on
seventeen, and where the two differ the Android one is the enum itself,
read in clear Kotlin, not a string recovered from a compiled binary.

Only the ones that said something *false* were changed; a paraphrase is not
an error, and `dhw_error_code` is a better entity name than
`ERROR_CODE_DHW`.

| id | was | is |
| -- | --- | -- |
| 344 | `linked_interfaces_count` | `ROOM_COUNT` -- a count of rooms |
| 100002, 100024 | `*_estimation_modes` | ventilation options, a `VentilationOption` mask |
| 100004, 100021 | `*_control_modes` | ventilation controls, a `VentilationControls` mask |
| 100196-100198 | `absence_schedule`, `*_target_temperature` | `PROG_ABSENCE` / `NIGHT` / `PRESENCE`, each a JSON `[temperature, offState]` pair and not a scalar |
| 100334-100341 | `new_schedule_*` | `THERMOSTAT_LIFESTYLE_HEATING_*` -- the lifestyle program, nothing new about it |
| 100078 | `identify_supported` | `VENTILATION_WINK_REQUEST`, read by `isWinkRequested` : a request, not a support flag |
| 358 | `air_circulation_scope` | `thermalAmbianceScope` -- nothing to do with air circulation |

358 is the one the Android enum does *not* carry : the app never reads it.
Its name here comes from the iOS list, which is the only source for it, and
which is wrong about every other id on this page at least once.

### Capability 153 has three states, and Atlantic never names it

`HEATING_STATUS`, read as `HeatingStatus { OFF "0", HEAT_UP "1", COOL_DOWN
"2" }`. Two things follow, and the second is the one that mattered.

(2026-09-25) The Navizone rooms (557-559) never report the third one : 153
reads 0 on all three, unchanged since 2026-09-07 on 557, through the
cooling season, and its history in Home Assistant is `off` throughout. So on
those rooms it says nothing about whether the unit runs, and cannot turn a
cooling action into idle the way it does for a radiator's heating.

**It was a binary sensor**, whose `is_on` is `value == "1"`. A device
reporting 2 read as off, silently, and the product that reports 2 is an air
conditioner while it is cooling -- including the room units this
integration is developed against. The corpus holds 23 readings of 153 and
every one is 0, so the captures could not have shown this: they were all
taken outside the cooling season. It becomes a string with `reads_as`, and
`BINARY` and `STRING` are built by the same platform, so nothing has to
migrate.

**The flame and the resistance were ours.** The app labels 153 nowhere --
its eight uses of `HeatingStatus` drive a colour and two booleans, and
there is no `R.string` near any of them. So a boiler saying "flame" and a
towel dryer saying "resistance" was an invention, defensible while the
value was a flag and incoherent once it can say "cooling": a flame that
cools is not a thing. One name for every product, which is what Atlantic
has.

The default was also wrong before that, and wrong in the way CLAUDE.md
warns about: `flame` was the shared default with the electric heaters as
the exception, so it claimed every product nobody had considered -- the air
conditioners included.

**It is off by default (2026-09-25).** On the Navizone rooms (557-559) it
reads 0 on all three and has not changed since 2026-09-07, through the
cooling season, so the entity sat at "off" on every room page while the
units cooled. Where it does move -- the radiators -- what it says already
reaches the climate entity's action, which reads the capability and not the
entity, and is unaffected. Anyone who wants the raw value turns it on.

**Except where it moves (2026-10-07).** That default was read off the
Navizone rooms and applied to every product, which is the shared-default
mistake the section below describes. On a boiler (typed `thermostat` or
`gaz_boiler`) and on an electric heater (`towel_rack`, `radiator`) it is
the burner or the element, and 1.4 showed it, on by default, as "Flame" and
"Resistance". gduteil/cozytouch's maintainer missed it on his Naema once it
went off. Those four types get it back on by default and in the main
section, under the same name ; the rooms, air conditioners and everything
else keep it off. Measured on fifteen captures gduteil's reporters sent :
Naema 2 Micro 25 and Duo 25 (56, 65) and Kelud (1381, 1382) report it ;
none of them was seen reading 1, so what the entity shows while heating is
the row's `reads_as`, not an observation.

### Capability 153 is whether it is heating, not what is burning

Atlantic calls it `HEATING_STATUS` and reads it as `HeatingStatus { OFF,
HEAT_UP }`. The flame and the resistance are *how* a product makes heat,
which is a per-product detail, and the row had it as the default : anything
that was not an electric heater read `flame`, with a fire icon.

That reached the air conditioners, which report 153 and have no flame --
nine model ids in the capture corpus do, including the room units on the
household this integration is developed against. So the default becomes
`heating`, and the two products that know what is producing it say so on
their own rows.

This is the rule in CLAUDE.md the row was breaking : model-specific
behaviour goes behind a per-product entry, never into the shared default.
A default written for one product silently claims every product nobody has
thought about yet.

### 312 is the hot-water control target, and it is read-only

The placeholder name `Temp_312` was there because the iOS extraction gave
**both 306 and 312 the name `currentControlTarget`**, and 306 was already
mapped as a schedule bound. One of the two had to be wrong and nothing said
which.

The Android enum separates them : 306 is `MAX_NUMBER_OF_MILESTONES_PER_DAY`,
which is what 306 was already mapped as, and 312 is
`DHW_CURRENT_CONTROL_TARGET`. The iOS extraction was wrong about 306, and
312 keeps the name. The corpus agrees on the unit -- 45 to 65 °C across
five model ids.

It also stops being writable. The app has `String getCurrentControlTarget`
and no writer, where 231 beside it has both a getter and
`writeManualTargetSetByUser`. So it was a number entity offering a command
the vendor app never sends, and on an unbounded range at that : the row
declared no min and no max, which is the other thing a placeholder leaves
behind.

### One table, one row per id, nothing derived

`CAPABILITIES` in `capability_table.py` is the whole mapping : 225 rows, in
id order, every one an `Entity`. There is no second table and no shorthand
that expands into it -- the 86 descriptors are written out like everything
else, because a row you have to know is generated somewhere else is a row
you cannot read in place.

`enabled_by_default` has no default. Every row states it, true or false, so
whether an entity shows up on a device page is answered by reading the row
rather than by knowing what the field falls back to. A row that omits it
fails at import, which is the point.

What a dict literal of 225 rows cannot say is that an id is written twice :
Python keeps the last one silently. So a test parses this file and counts
the keys, rather than reading the table back, where the duplicate is
already gone.

### Twenty descriptors read as what they are, and the ones left alone

There was a `SELF_DESCRIBING_CAPABILITIES` table saying "the name is
everything we know", one name per id. For twenty ids that stopped being
true once the vendor app's readers were read
(app 3.31.0, `docs/research/methods.md`), and `STRING` is still what
most of them say. They stay diag and stay **off by default**: knowing the
encoding is not a reason to put twenty more entities on everybody's device
page, and the flag is what makes the descriptor family cost nothing.

That table is gone, and so are the three decoding ones beside it
(`CAPABILITY_BIT_FIELDS`, `CAPABILITY_VALUE_SPACES`,
`CAPABILITY_SPEED_SETS`). All four folded into the `Entity` row: a
descriptor is a row saying `STRING`, `DIAG` and `enabled_by_default=False`,
and a decoding is that row's `bits` or `reads_as` -- 20 rows carry `bits`
today and 12 carry `reads_as`. The shared spaces are module-private tuples
the rows point at (`_HVAC_MODE_BITS`, `_SERVICE_VALUES`, `_SPEED_SETS`),
which is what keeps two ids in one space from drifting apart.

The type lives on the row and not in a branch of its own, and that part is
unchanged. A branch would have to restate the name, the category and the
flag for each of the twenty, and the coverage test that walks this table
and asserts "arrives switched off" would stop reaching them -- twenty
diagnostic entities silently turning themselves on breaks no test.

**The merge reversed an argument this entry used to make, and the property
it protected still holds.** The three decoding tables were kept separate
because they are read with the value at every poll while the descriptor
table is read once at setup, and capability 166 is why that matters: its
mask shrinks with the season, so a decoding settled at setup would show
last winter's modes until Home Assistant restarts. What makes the merge
safe is that `describe_capability_value` reads `bits` and `reads_as` off
the row at every call rather than resolving them when the entity is built,
so the row is read twice for different things -- once at setup for the
name, the type and the category, and again on each poll for the decoding.
Anything that pre-resolves a row's decoding puts 166 back.

`bits` and `reads_as` stay two fields rather than one, for the reason the
`Entity` docstring gives: 4 read as a sum is the third flag and looked up
whole it is the fourth member, both readings look sensible, and only the id
says which. A row setting both fails
`test_no_row_decodes_its_value_two_ways`.

- **Minutes** (296, 307, 331, 332, 333): the app reads them with
  `toIntOrNull` in its prog-in-range feature, and 331 reads 1440 on eleven
  models -- the minutes in a day, which is what named the unit.
- **Degrees** (352-357, 103199): `float getDayAbsenceTemperature` and its
  siblings, beside the setpoints the climate entity already reads. The
  corpus has 18/19/18/26/24/26 on ten models each; 103199 appears in no
  capture at all and is typed on the app's word alone.
- **Flags** (157, 381, 100078, 100102, 100103, 103150, 104050, 104051):
  each has a reader returning `boolean`. All but 103150 read 0 on every
  capture, which is why the corpus could not settle them and the app can:
  constant is not the same as false. 103150 reads 1 on all fifteen
  readings of the corpus, and 0 only on issue #161's dump.

Left as raw strings on purpose:

- **294, 340, 295, 330** are steps (`TEMPERATURE_UPDATE_STEP`,
  `DHW_STEP_PROG_RANGE`). A step is not the quantity it steps, so 294 is
  not a temperature -- a `device_class` of temperature on it would put a
  "0.5 °C" reading into long-term statistics. `INT` would be honest but
  changes nothing: `sensor.py` builds it with the same class as a string,
  no unit and no state class. The precedent is 102022, the air-circulation
  duration step, already `INT` and already diag.
- **Counters** (93, 236, 244, 306, 329, 100000, 100301), same reason.
- **100300** is `float getProgramStartingDay`, and the app's `ProgDay`
  enum runs 1 (monday) to 7. The corpus reads 0 and 1. Two sources against
  the only one that speaks for real hardware is not enough.
- **105122** is a `long` of epoch milliseconds. No `CapabilityType`
  renders that, and adding one is its own change.
- **224 and 103034** are masks, handled above.

### Six more masks, and the two bits the corpus could not place

The vendor app's `fromBitField` classes were read whole in September 2026
(app 3.31.0, `docs/research/methods.md`). The twelve tables
already here matched it member for member, which is the useful part: it is
the check that says the reverse-engineered ones were right.

Two bits were missing, and both had been seen on real hardware with no
name: **164 bit 10 (1024) is `dhw_production`**, read on 1040, 1298 and
1307, and **100013 bit 1 (2) is `boost`**, the second milestone type.

Six ids were masks read as a bare integer. 100004 and 100021
(`VentilationControls`) are the interesting pair: every value the corpus
holds -- 197, 205, 201, 49, 9, 1 -- decodes with no bit left over, which
none of the older tables can claim. 100002 and 100024
(`VentilationOption`) leave bits over. 103034 and 224 have exactly one
named member each (`antifrost` at 16, `water_flow` at 2) and the corpus
shows mostly other bits, so what they mostly report is the leftover count.

**224 is a mask, not a flag.** The app's method is
`boolean getEstimationSupport`, which reads like a boolean and is not: the
body is `fromBitField(...).contains(WATER_FLOW)`. The corpus reads 125,
113, 3 and 1. A capability is not typed by the signature that consumes it.

**188 bit 8 (256) is still unexplained.** `HomeService` has four members in
both copies of the class, and 257 is in the corpus.

### The speed sets (350, 100800) name a set, and `4` names one speed

These two ids are not a bitmask and not a member of an enum : one number
picks a whole set of speeds. The vendor's app has the mechanism as its own
method, `buildListFromValue`, next to `fromBitField` and `fromValue`. Here
the two ids read it through `reads_as`, pointing at `_SPEED_SETS` -- a
value looked up whole, which is the same shape as an enum and not the same
thing, and why `reads_as` is not called `values`.

`SpeedAirMixingState` and `VentilationSpeedMode` carry the same table, and
**`4` returns the auto speed alone** -- it used to read here as "on, auto",
which no capture contradicted because no capture has ever shown a 4. Every
capture that reports them reads 0 on 350 and 2 on 100800. The HUB Navizone
rooms report 350 but neither 100800 nor 100801, so their climate has no
fan mode at all (diagnostics of 2026-11-13).

The app also has a fallback : a value outside 0-4 yields the full set, and
a *different* full set per id (air mixing includes the quiet speed,
ventilation does not). That is not reproduced. An unknown value is left
undescribed, so the raw number reaches the entity -- on a diagnostic
sensor whose reason to exist is investigating unknown hardware, the number
is worth more than a guessed set.

**The sets pick the speeds** (issue #208). The app builds a room's fan
speeds from 100800 and its air-circulation speeds from 350, with no
per-model table ; here `apply_capabilities` does the same with
`SPEED_SETS`. The tables `fanModes` and `AirCirculationSpeeds` stay as the
vocabulary -- which value writes which speed -- and the set picks from
them. No set reported, or one outside 0-4, keeps the table whole, which is
the app's fallback too. Since every capture that reports them reads 2 and
0, which are the tables exactly, no device seen so far changes.

Air circulation offers low, medium and high only. Its table has no auto
and no quiet, so a set naming auto (2, 3) does not add it as a choice, and
4 leaves a fan that runs or does not : there is no capture of a 350 other
than 0 to say what writing 5 to 102004 does. What 102004 *reads* is wider
: the catalogue's `THAMB_FanSpeedRecirculationMode` has 4 quiet and 5
auto, so the row says so in `reads_as`. Home Assistant shows no select
option it does not list, so the select adds the speed the unit runs to its
options while it runs it, and drops it when the unit moves back to a
choice. Picking it rewrites nothing. The fan cannot show it : quiet and
auto are not a point on a percentage, and its percentage reads unknown.

### `FAN_MODES` / `SWING_MODES` : global vocabularies, not model data

The value/label pairs `model.py` repeats per model are the vendor's own
enums, embedded once in the app : fan speeds are `low / medium / high /
quiet / auto` with the API value one above the enum index (1 low … 5 auto ;
4 is the quiet speed, which the app drives through 100802 instead), louver
positions are `position1..4` at face value. The corpus reads only values
inside those ranges. So availability is the presence of 100801 / 100803,
and the pairs themselves are constants.

### The identity fields

`modelFamily` is the API's own taxonomy — 13 values, closed list, from the
app's parser of that field — but it is only populated on the head device of
an installation : on a captured Navizone account every room unit and zone
behind the hub reads null, and their `longName` is `ROOM_n` / `---`. Hence
the two extra inputs : a child falls back to its master's family, and being
named `masterDeviceId` by anybody makes a device the hub of its line, since
the family cannot tell the head from the units. The user-facing name is
capability 154 (the room name typed in the vendor app), then `customName` ;
the commercial name is the one thing the derivation cannot produce.

## `custom_components/cozytouch_cloud/magellan/sensor.py`

### A reading of zero is a reading

`CozytouchUnitSensor.native_value` asked `if self._last_value:` and returned
None otherwise. Every way a device says zero is falsy -- `0`, `0.0`, `"0"`,
and the `"0.00000000000000000000"` the API actually sends -- so a sensor
reading zero reported *unknown*. An outside temperature at 0 C, an idle power
at 0 W and a thermostat with no probe all came out identical, and none of them
was in fact unknown.

It surfaced from the other end: the reporter on gduteil/cozytouch#69 has a
`Température Thermostat Z1` sensor reading "Inconnu" while the climate card
next to it says "Actuellement : 0 °C". Same capability, two readings, because
one goes through this property and the other does not.

The guard is now against None and the empty string. Two things it deliberately
does not change: an unparseable value still reads as 0.0 rather than as
unknown, which is inherited and which `tests/test_sensor_values.py` pins with
its reasons; and nothing here decides whether a zero is *meaningful* -- a
thermostat with no probe genuinely reports 0, and that is the mapping's
problem, not the sensor's.

The same method scaled before it looked: `float(value) * self._display_factor`
on a capability the device had stopped reporting is a TypeError, reachable by
any ENERGY capability declared in kWh. Guarded in the same place.

### Durations are minutes with a unit, not a formatted clock

Every capability the mapping types `TIME` is a duration, and none of them is
a time of day. The nine are 159 `override_remain_time_z1`, the boost
pair (232 `boost_total_time`, 233 `boost_remaining_time`), 102023
`air_circulation_remaining_time`, and the programming constraints -- 296
`schedule_minimum_interval`, 307 `heating_period_min_duration`, 331/332 the
range bounds, 333 `heating_period_max_duration`.

They were rendered by hand into `"%02d:%02d"`, with a `"Nd "` prefix past a
day. So `heating_period_min_duration`, which a boiler reports as 480, read
`08:00` on the card -- eight hours shown in exactly the notation that means
eight o'clock. `heating_period_max_duration` at 1440 read `1d 00:00`, which
is a day written as if it were not one.

mmnlfrrr/cozytouch@4783f88 found the same thing on an ACI HYB water heater
and replaced the formatter with another formatter, spelling the units out.
That fixes the misreading and costs a new module, a new test file, and a
string with `j` for *jours* baked into it -- this integration ships five
languages, so a German install would read `2 j 2 h`.

The reading is a number of minutes, so it is reported as one:
`SensorDeviceClass.DURATION`, `UnitOfTime.MINUTES`,
`SensorStateClass.MEASUREMENT`, through the `_unit` builder every other
dimensioned type already goes through. Home Assistant renders and localises
it, the recorder keeps statistics, and a template can do arithmetic on a
remaining-boost counter instead of parsing `1d 01:05`. The class it replaces
is deleted rather than rewritten.

What this gives up: nothing now prints `8 h` in a single glance -- the state
is `480 min`, which is longer to read and impossible to misread. If a card
ever wants the spelled-out form, that belongs in the card.

### The fault-code matrix is decoded, not shown raw

Capabilities 150, 290 and 303 (home, DHW and room fault codes) arrive as a
matrix the device fills with zeroes when healthy, and used to be surfaced as
that raw matrix -- a ten-row string nobody could read. Decompiling the app
(research, August 2026) named the row shape: `[system, majorCode, minorCode,
level]`, the exact key format Atlantic's own fault table uses
(`50_10_0_1`…). `decode_error_code` turns the matrix into the codes that are
active, so a healthy device reads `OK` and a faulted one reads its code list.

What counts as "not a fault" rests on the captures, and is two rules: an
all-zero row is healthy, and a row carrying `255` (`0xFF`) in any field is an
empty slot. The sentinel is well-supported -- whole accounts report the same
`[0,255,0,4]` row repeated ten times, which is one empty ten-slot list and
not ten identical faults. The `0xFF` reading is the app's, confirmed against
that repetition.

One limit is deliberate. No capture has ever shown an *active* fault row, so
the `system_major_minor_level` join is derived from the format, not from a
decoded example -- if a real fault ever legitimately carried a `255`, this
would read it as empty. `OK` is a plain, language-neutral token rather than a
translated state, matching the raw-string diagnostic sensors around it.

The other limit -- that the code was shown and never its meaning -- has since
been lifted; the entry below says how.

### The fault's meaning is fetched, not shipped

Mapping a code to its human text needs Atlantic's fault-string table, and that
table is theirs. It is now read from them at the moment it is needed rather
than copied here: `productmodels/models/{modelId}/detailederrors` answers the
whole table for one model, and `parentProductErrorCode` is the matrix row
packed one field per byte (`docs/api-surface.md`, 16/09/2026). So the lookup
is exact rather than heuristic, and nothing of theirs sits in this repository.

What it costs a household is the point of the shape. The table is read only
when a row is actually active, which on a healthy account is never, and it is
cached per model for the session -- including the empty table a failure
yields, so a route that keeps refusing is asked once rather than once a poll.
An air conditioner has no table at all (404), which is why the fetch treats
"no answer" as an ordinary outcome and not an error.

The label lands in the sensor's *attributes*, not its state. The state stays
the code: it is what automations already match on, a label runs past what a
state may reasonably hold, and a lookup that misses then degrades to exactly
the behaviour that came before. Beside it, a repair notice is raised per
device and per code, `is_fixable=False` -- nothing Home Assistant does settles
a hydraulic pressure fault, and the notice exists to say, in the vendor's
words, what the hardware is complaining about. It clears itself when the code
stops being reported.

### The last-poll sensor stays available through the failure it dates

`CozytouchLastPollSensor` overrides `available` to "a poll ever succeeded"
instead of inheriting the CoordinatorEntity reading, which follows the *last*
poll's outcome. The default would take the sensor down with everything else
the moment the API stops answering -- which is exactly when "how old is what
the entities show" is the question being asked. A 429 backoff never trips
either reading (the coordinator deliberately treats it as a skip, not a
failure), so the override only shows during a real outage: every value sensor
goes unavailable, and this one keeps naming the moment the data stopped
moving.

Two smaller choices ride along. The date is stamped by the setup-view read
itself (`CozytouchAccount._read_setup`), so `connect()` counts as the first
poll and the sensor is never born empty. And it is surfaced per device even
though one account-level request refreshes everything, so the reading sits on
the device whose values it dates -- the duplication is the account beat made
visible, not N measurements.

## `custom_components/cozytouch_cloud/__init__.py`

### Setup registers every device itself, before the platforms

A device used to exist in the registry only once some platform added entities
for it. That is a race: `async_forward_entry_setups` runs the platforms
concurrently, and a room unit's `device_info` names its gateway in
`via_device` -- so any platform that reached the room unit before one gave
the gateway an entity registered a link to a device that was not there. It
was not theoretical: calendar and climate, which build nothing for a gateway,
did exactly that on a live install (HA log, 2026-08-28, `via_device
('cozytouch', <gateway subentry>)` "non existing"), and Home Assistant
announces that 2025.12 stops honouring such a link instead of warning.

So `async_setup_entry` now walks the subentries and calls
`async_get_or_create` for each -- gateways first, since the children's links
point at them -- before forwarding a single platform. The platforms then find
the device already there and merely restate it, which is why the description
they use (`device_info_for`) moved to `hub.py`: one function serving setup
and entities keeps the two registrations identical by construction.

`get_via_device` itself is unchanged. Its check -- link only when the gateway
is a subentry of the same entry -- was always right; what it could not see is
*when* the gateway's device would appear. Registration order is the other
half, and `tests/test_topology.py` pins both.

### The gateway link is declared by registry id, not by identifiers

`via_device` names the gateway by its identifiers and lets the registry
resolve them; `via_device_id` names the registry id outright. The first is
deprecated, and on a current Home Assistant it does more than warn. The
deprecation report walks the stack for an integration frame to attribute
itself to; called from an entity's `device_info` there is none -- the call
comes from `entity_platform`, core code -- so the report raises a RuntimeError
instead of logging, and `_async_add_entity` dies with it.

Three hours of debug logging on a live install (2026-09-13, HA 2026.9) show
what that costs: `Error adding entity None for domain binary_sensor with
platform cozytouch`, once per room unit, every setup and every retry. Every
room unit's cloud-connectivity sensor was silently missing. Only
`binary_sensor` appears in the log because it was the only platform that
carried its *own* copy of the description -- the rest go through
`device_info_for`, whose device the registry already held from setup, so
their `async_get_or_create` came back with nothing to update and never
reached the report. One copy of a description is not tidiness here; it is the
difference between one platform failing and all of them.

So `device_info_for` resolves the gateway and declares `via_device_id`, and
the copy in `binary_sensor.py` is gone -- it now calls `device_info_for` and
overrides `name` alone, which was the only field it ever said differently.

The resolution is a registry lookup, which is why it is not a straight swap.
`via_device_id` naming a device the registry does not hold raises outright,
where the deprecated key merely warned; `via_device_info` answers with no link
at all in that case. Setup registering gateways first (above) is what makes
the lookup find something, so the two halves are one mechanism.

The lookup names the entry as well as the identifiers :
`async_get_device_by_identifier(via_device, entry_id)`. The plain
`async_get_device(identifiers=…)` warns from 2026.9 and stops in 2027.8,
because identifiers are no longer unique across config entries -- logged on
a live 2026.11.1 install (2026-11-10). The gateway is a subentry of the same
account entry as the rooms that name it, so the entry is the coordinator's.
The keyed lookup arrived in 2026.8.0 with `via_device_id`, so it sits inside
the same branch and needs no second one.

`DeviceInfo` gained `via_device_id` in **2026.8.0** -- bisected over the PyPI
wheels, since the field is a TypedDict key and no release note names it: 2026.7.0
does not have it, 2026.8.0 does. The declared floor is well below that, so both
spellings have to be reachable; `_VIA_DEVICE_ID_SUPPORTED` reads `DeviceInfo.__annotations__`
rather than comparing versions, as the climate temperatures and the LLM
tools' answer now do too (their sections, above and below). It goes when the
floor passes 2026.8.0, which is not a floor worth having for it -- Home
Assistant removes `via_device` in 2027.8 and the branch expires on its own.

The Overkiz side declared its own link, a zone's or a tank's to the heat
pump's main component, and kept the deprecated key : #339's log, on a
current Home Assistant, names `select.py` and `via_device`. Both halves
now go through the one `via_device_info`, in `account/device_link.py`,
where each may import it ; setup registers every Overkiz tile's device
before the platforms, main components first, as it does the gateways, so
the lookup finds the heat pump. `overkiz/entity.py` describes a device as
keywords too. Run on the fixtures in the test Home Assistant, on no
hardware.

In 2026.11 `DeviceInfo` became a dataclass. It still reads and writes as a
mapping and keeps `via_device_id` in its annotations, so the check holds
there ; only a test that merged one into a dict with `|` had to change.
2026.12 deprecates the mapping side, and the link now travels as keywords :
see *Home Assistant 2026.12's deprecations (issue #248)*.

`tests/test_topology.py` pins both spellings on whichever release the job
installed, rather than asserting whatever the installed `DeviceInfo` happens to
declare: a test that says one thing at the floor and another at the pin proves
neither.

### A timeout that stringifies to nothing named nothing

The same log carries `Error requesting Cozytouch_1000 data: Network error
reading the setup view: , forcing reconnect`. The message is not truncated:
`asyncio.TimeoutError` -- what aiohttp raises past `REQUEST_TIMEOUT`, and the
commonest failure on this API -- carries no args, so `f"{err}"` is the empty
string. The one line that exists to name the cause named nothing, and the
traceback that does name it is behind a debug level nobody has on.

`account.why(err)` is `str(err) or type(err).__name__`, used at the five sites
that format a network error. A fallback, not a replacement: an error that says
something keeps saying it.

### The per-day program sensors give way to the calendar (issue #42)

A device that reports a whole program block gets a calendar for it, and the
seven diagnostic sensors next to it render the same days as truncated strings
-- fourteen near-identical rows per air conditioner (screenshot on the issue).
The first plan was one consolidated sensor per block, state = today and the
week as attributes; it died in review against what already exists: the
calendar *is* that view, with the setpoints as event titles and
`calendar.event` as "the setpoint in charge right now". Deleting the sensors
was considered next and dropped too -- disabling gives the same device page
with a two-click way back for whoever reads one in a template.

So there are two halves, and the whole-block rule gates both, because a
partial block builds no calendar and its per-day sensors stay its only view:

- the mapping ships a covered block's days `enabled_by_default: False`
  (`capability.py`), which Home Assistant only reads when an entity is first
  registered -- new installs and new devices;
- the 2.2 entry migration (`async_migrate_entry`, `MINOR_VERSION` in the
  config flow) disables the ones an existing install already registered.
  Exactly once, which is the point of doing it as a migration rather than at
  every setup: somebody who re-enables a sensor must never find it disabled
  again. `disabled_by=INTEGRATION`, and a sensor already disabled by the user
  keeps saying USER.

The two halves read "whole block" off different evidence, and the gap is
known: the mapping checks the ids the device *reports*
(`availableCapabilityIds`), the migration checks the ids the registry
*holds*, while the calendar checks the seven *values* are not None. A block
fully reported with a null day would be disabled here and get no calendar --
no capture has ever shown one, and a wall of unknown-valued sensors is not a
view worth keeping enabled for that case. The milestone blocks
(100320-100333) have no calendar and stay enabled. The time ranges (245-251)
have had one since *A tank's time ranges are written*, and stay enabled too :
they are on dashboards already, one row per day and nothing beside them.
`tests/test_prog_visibility.py` pins all of it.

## `capability.py` : reading the descriptor capabilities

### Where the tables come from, and what they are not

The `supported_*` / `available_*` capabilities are bitmasks, and the ids
around them are small enumerations. Neither the API nor the iOS app says so
in any readable form -- three passes over the iOS binary logged the DHW
masks (168, 336, 105012) as unresolved. The **Android** app settles it: its
capability layer is Kotlin rather than compiled Swift, so the enums, their
masks and their API values are readable as source. The `bits` and
`reads_as` a row carries are that reading.

Two properties of it matter when editing them.

**A member can own several bits.** The app tests `mask & value != 0`, not
`mask & value == mask`, which is what lets `auto` claim bits 1 and 2 at
once. A table written as one-bit-per-member would read 415 and 411 as
different mode sets, and they are not.

**The two mode spaces are different enums.** 166 and 100022 are the HVAC
space (off / auto / cool / heat / fan / dry, plus emergency heat,
pre-cooling and sleep which are values but never appear in a mask). 217 and
100023 are the control space (basic, prog, lifestyle prog, heating
anticipation, unexpected events, auto, energy saving, absence, scheduled
absence). They carry numbers of similar size -- 411 against 3331 -- and
reading one with the other's table produces plausible nonsense. Across the
whole capture corpus, split this way, **neither space leaves a single bit
unaccounted for**.

### What was left out, and why

The app also carries ventilation control and option masks that would fit
100002 / 100004 / 100021 / 100024, and a single-bit mask for 224. They are
not in the tables: on the captures, 10 of 38 readings of 100004 and 100021
set bit 7, which is past the last member the app names, and 13 of 15
readings of 224 set bits its one member cannot explain. Either those ids
are not what the app calls them, or the enum read out of it is partial.
Naming the low bits of a mask whose top bits are unexplained is how a wrong
reading gets believed, so they stay raw.

Where a mask *is* decoded and a bit is still unclaimed -- 164 bit 10, 188
bit 8, both seen on real accounts -- the reading says so (`unknown (1024)`)
rather than dropping it. These entities exist to investigate hardware
nobody here owns, so the bit nothing names is the interesting part. The
number the device sent stays on the entity as a `raw` attribute for the
same reason.

### Five hot-water ids named off the Android enum, not off a capture

The app's `Capabilities` enum names 244, 105011, 105122,
105906 and 105907, and the mapping had nothing for the first three and the
placeholders `Target 105906` / `Target 105907` for the last two. The names
here are the app's, transliterated to the naming already in the table:

| id | The app's name | Here |
| -- | -------------- | ---- |
| 244 | `DHW_MAX_NUMBER_PROGRAMMING_RANGE_PER_DAY` | `max_schedule_ranges_per_day` |
| 105011 | `DHW_SUPPORTED_MODES_CAPABILITIES` | `supported_dhw_modes` |
| 105122 | `DHW_BOOST_END_TIMESTAMP` | `dhw_boost_end_timestamp` |
| 105906 | `DHW_V40_APPLIED_SETPOINT` | `v40_applied_setpoint` |
| 105907 | `DHW_V40_MANUALLY_FILLED_BY_USER` | `v40_setpoint_filled_by_user` |

244 is the max counterpart of 329 (`DHW_MIN_NUMBER_PROGRAMMING_RANGE_PER_DAY`,
mapped as `min_schedule_ranges_per_day`), and so takes the same shape. It is
a different bound from 236, which the app calls
`DHW_MAX_NUMBER_MILESTONE_PER_DAY` -- ranges and milestones are two things,
and a mapping that merges them reads one device's limit onto the other.

105011 carries the same `DHWMode` mask as 168, so its row's `bits` points at
`_DHW_MODE_BITS`, the table 168 already uses, the way 105012 pairs with 223.

What the enum does **not** settle is the encoding of 105122. The name says a
Unix timestamp and the fork this was compared against reads it as one, but no
capture here holds a value, so it arrives as a raw string and switched off --
the rule for any capability whose encoding is unverified. A reading turns it
into a real timestamp.

105907 is the one to be careful with. `MANUALLY_FILLED_BY_USER` is not "the
setpoint the user set": the mapping types both 105906 and 105907 as
temperatures between 15 and 65 °C, so the reading carried here is the V40
setpoint *as filled in manually*, against 105906's *applied* one. Nothing in
the corpus shows the two disagreeing, which is what would prove it.

Every id here is hot-water, and no device on hand reports one. The evidence
is the app's own enum and nothing else -- which is stronger than a guess and
weaker than a capture.

### Twelve more ids the enum names and the corpus confirms

Walking the app's whole `Capabilities` enum against the mapping,
rather than only the ids the fork happened to touch, left 14 named by the app
and mapped nowhere here. Eleven are taken. `9812 DEBUG` and `106 POWER` are
not, because a name that vague buys an entity nobody can read, and `100014
ROOM_TYPE` is not either: it is one of the two ids a thermal zone reports,
and a zone deliberately resolves to no entity at all. Naming it is what
`test_a_zone_maps_to_nothing_at_all` exists to catch, and it caught it.

What makes these better evidence than the five above is that
the corpus's `by-capability.md` (`docs/research/corpus.md`) holds values for most of them:

| id | The app's name | Here | The corpus reads |
| -- | -------------- | ---- | ---------------- |
| 352 | `ABSENCE_DAY_HEATING` | `absence_day_heating_temperature` | 18, on 10 models |
| 353 | `PRESENCE_DAY_HEATING` | `presence_day_heating_temperature` | 19, on 10 models |
| 354 | `PRESENCE_NIGHT_HEATING` | `presence_night_heating_temperature` | 18, on 10 models |
| 355 | `ABSENCE_DAY_COOLING` | `absence_day_cooling_temperature` | 26, on 10 models |
| 356 | `PRESENCE_DAY_COOLING` | `presence_day_cooling_temperature` | 24, on 10 models |
| 357 | `PRESENCE_NIGHT_COOLING` | `presence_night_cooling_temperature` | 26, on 10 models |
| 100000 | `THERMAL_ZONE_NUMBER` | `thermal_zones_count` | 1, 2, 3 |
| 100196 | `PROG_ABSENCE` | `absence_schedule` | nothing |
| 102006 | `AIR_MIXING_MODES_AVAILABLE` | `air_circulation_available_modes` | 285, on 3 models |
| 102020 | `AIR_MIXING_ACTUAL_MODE` | `system_service` | 3, on 3 models |
| 105636 | `DHW_COMFORT_MODE` | `dhw_comfort_mode` | 0 and 1 |

The six 352-357 are the find. Ten distinct models report them, fifteen
readings each, and every reading is the same number: 18/19/18 in heating and
26/24/26 in cooling. Those are °C, and they line up as a comfort grid --
absence colder than presence in heating and warmer in cooling, night
following day. The name and the number agree, which neither does alone.

They are named the way 100197 and 100198 already are (`*_temperature`, raw
string, off by default) rather than typed as temperatures. The corpus shows
what they read, not whether anything writes them, and nothing here has ever
seen one move.

102006 is the one the corpus actually decodes: 285 is
1|4|8|16|256 against `_AIR_CIRCULATION_MODE_BITS` -- off, auto season, cool,
heat, dry -- with no bit left over. So its row's `bits` points at the table
102005 already uses. 102005 is
`AIR_MIXING_MODES_SUPPORTED` and 102006 is `..._AVAILABLE`; the supported /
available pair is kept in the names because the app keeps it.

102020 reads 3, which is not one bit of that table and not obviously one
member either, so it stays raw.

### The chain reads in ascending id order

119 branches on disjoint ids, so nothing but reading order depends on where a
branch sits -- which is why it drifted. Ids were landing wherever the commit
that added them happened to be editing: 303 between 184 and 196, 150 and 290
after 102024, 312 after 105907, 100320 after 100507. Looking an id up meant
grepping for it instead of scrolling to it.

The rule is ascending by the branch's lowest id, range branches sorting on
their low bound, and `test_the_mapping_reads_in_ascending_id_order` is what
keeps it rather than anyone remembering. A new branch goes where its number
goes.

The reorder itself is provable: `tests/snapshots/` did not move a byte.

### The enum is not the catalogue

Worth recording, because it is the question this walk was meant to answer.
The app names 187 ids; the mapping now claims 206. **46 of ours are absent
from the enum**, including 1, 2 and 8 -- the base HVAC modes, which every
device on every account reports.

So the Android enum is not the capability catalogue `docs/api-surface.md`
says does not exist. It is what the *app* knows how to display, which is a
different and smaller thing. Recouping it against the corpus is worth doing
again when the app ships a new version; treating it as exhaustive is not.

### `read_setpoint` : hundredths, but not for hot water

The app divides a program slot's target temperature by 100 when it reads
above 40, so a slot storing 1950 shows as 19.5 °C. No capture here has ever
shown one -- this is the app's rule, carried because a device that did it
would otherwise put 1950 on a dashboard.

It is scoped to the thermostat blocks (196-209, 100320-100333) on purpose.
The hot-water block (237-243) reports 50, 54, 60, 62 and 65 in the corpus:
real tank setpoints, all above the threshold. Applying the rule there would
turn a 65 °C tank into 0 °C, which is why `parse_slots` takes the
capability id and does nothing without one.

## `custom_components/cozytouch_cloud/magellan/number.py`

### Four classes that were one

`TemperatureAdjustmentNumber`, `TemperaturePercentAdjustmentNumber`,
`HoursAdjustmentNumber` and `MinutesAdjustmentNumber` differed in three
things -- what they declare about themselves, how an API value becomes a
displayed one, how a displayed one goes back -- and were copies of each other
in the hundred lines around those three. The bound alone, four lines of
`if value < min ... elif value > max`, was written eight times: once per read
and once per write in each class.

They are now one base class and its subclasses carrying `_from_api`,
`_to_api` and their own declarations, which is 134 lines less. Three are left
-- `HoursAdjustmentNumber` went with the override duration below, since it was
the only row that produced it. The names survive because `async_setup_entry`
dispatches on them, and every one of them
claims the same unique id it always did (`..._number_<capabilityId>`), so no
install wakes up with a renamed entity. That is what made the merge safe, and
`tests/test_number.py` pins it -- along with what each one reads and writes,
which nothing tested at all before.

### Setting a value now asks for a refresh whatever the unit

Hours and minutes called `async_request_refresh()` after a write; the two
temperature entities did not. Nothing distinguishes them -- the same
capability write, the same cloud, the same wait -- so a setpoint typed into a
temperature box sat unreflected until the next account poll, up to
`POLL_INTERVAL` later, while a duration updated at once. It reads as
an omission rather than a decision, and the base class now refreshes for all
four.

### A ceiling reported as 0 collapses the range, and is left alone

`TemperatureAdjustmentNumber` re-reads its bounds from the device on every
update, through `lowestValueCapabilityId` and `highestValueCapabilityId`. The
guard is `if highestValue:` on the string the API sends, so `None` is ignored
but `"0"` is taken -- and a ceiling of 0 leaves a number entity that cannot be
set to anything.

That is almost certainly wrong, and it is pinned as it stands
(`test_a_bound_reported_as_zero_collapses_the_range`). Nothing in any capture
says whether a device reports 0 for a bound it has not been configured with,
and the suite here is characterisation: changing the reading on a guess would
be inventing behaviour for hardware nobody has looked at. It changes when a
dump shows one.

### The device description is declared once

Five classes carried the same three-line `device_info` property and a sixth
carried its own copy of the whole description -- which is the one that broke
(above). `CozytouchDeviceEntity` in `hub.py` carries it now; a platform class
inherits it and says nothing. `CloudConnectivity` still overrides `name`,
which was always the one field it meant to say differently.

## The declared floor

### 2025.12.0, and what raising it did not buy

The floor was 2025.4.0, and it was found by running the suite against
candidates rather than by reading changelogs. Config subentries -- one entry
per account, one subentry per device, the shape this integration is built on --
are absent from 2025.2.0: `ConfigSubentryFlow` does not import, and
`tests/test_floor.py` says so. The whole 2025.3.x line, which does have them,
cannot be installed at all: it pins `aiohttp==3.11.13`, which PyPI has since
yanked for a regression. A floor nobody can install is a claim nobody can test.

It was raised to 2025.12.0 -- the first of the last 2025 line -- in September 2026,
for no reason stronger than age: nothing in the integration needed an API from
it, and supporting an April 2025 release from late 2026 costs a matrix
combination somebody has to keep green and buys nobody anything.

What it did **not** buy is worth writing down, because it was the reason the
raise was proposed. `via_device_id` arrives in 2026.8.0, not in 2025.12, so
`_VIA_DEVICE_ID_SUPPORTED` survives the raise untouched. Measuring that before
editing anything is what kept the change honest about its own value.

The candidate was validated by running the whole suite against it, which is
also how the one surprise surfaced: `pycares<5`. Home Assistant pins aiodns,
aiodns does not pin pycares, and pycares 5 renamed the result types aiodns
annotates with -- so `import aiodns` raises `AttributeError: module 'pycares'
has no attribute 'ares_query_a_result'` and all twenty-one test files fail to
collect, with nothing in the error naming pycares. A real install never sees
it; it is an artefact of resolving an old release's dependencies fresh today.
The pin lives in `requirements_test_min.txt` and nowhere else, since the
current release resolves it correctly on its own.

## `.github/workflows/release.yaml`

### It installs with pip, where tests.yaml uses uv

The job is dispatched by hand a few times a year, so the minute it spends is
not worth the change on its own. Leaving it on pip also keeps a standing
proof that the requirements install without uv, which is what a contributor
following the README has.

### A beta is a prerelease named after its issue

A fix nobody here can check on hardware is better tried by the person who
reported it before everybody gets it. Issue #237 (Sauter heaters behind a
CozyBox, 2026-12-01) was the first : the release job took CalVer only, so
the one way to hand the reporter a build was a release every HACS user would
be offered.

So the job also takes `YEAR.MONTH.PATCHbN`, where N is the issue the beta is
for and PATCH counts that issue's betas from 1 -- `2026.12.1b246` is the
first beta for #246, `2026.12.2b246` the second -- never the next free
number across every issue. It publishes it as a GitHub prerelease. HACS lists a prerelease only to
somebody who turned on beta versions for this repository, and orders it
below the release of the same number, so `2026.12.0` supersedes
`2026.12.0b237`. A second beta for the same issue moves the patch on
(`2026.12.1b237`) rather than take another issue's number, and the release
that follows has to be at least that patch, or HACS shows it as older to
whoever ran the beta. The form is PEP 440's, as Home Assistant's own betas are,
which is what the manifest's version is checked against.

The changelog of a release starts from the last tag that is not a beta,
otherwise a release cut after a beta would list only what came since it.
The job can be dispatched from the pull request's branch, so a beta needs no
merge ; the manifest on that branch has to carry its version all the same.

**A build for one tester is dated 2000.** A beta in the current month is an
update for everybody who turned beta versions on. The Overkiz read (#260)
is for one person with the hardware, so its build is `2000.1.1b260` : the
job's pattern takes it, it sorts below every release there is, and it is
meant to be picked by hand from the version list rather than offered. That
it is offered to nobody is the intent, not something measured on HACS or
the Marketplace yet. The manifest goes back to the released version before
the pull request merges.

## `custom_components/cozytouch_cloud/magellan/hub.py`

### The poll is the account's, every 60 seconds, and a write does not wait

The setup view carries every device, so the beat is one request a minute
whatever the account holds, where the per-device poll it replaces was one per
device per minute — five for the gateway-plus-four-units account in
`docs/api-surface.md`.

It ran at 30 s for a while, on the argument that the new shape had bought the
headroom. What that bought was half the latency on a change nobody made from
Home Assistant — a schedule firing, somebody turning a dial on the wall — and
those are not events anybody is watching a dashboard for. What is watched is
the second after a write, and a shorter beat is a poor way to pay for it : it
spends every minute of every day on the one minute that matters.

A write pays for it directly instead. It refreshes the device written to, then
reads the account at once and once more at `WRITE_SETTLE_DELAY`, which is what
the other devices get : a capability can be the whole home's — air circulation
(102024) is — and the device that wrote it is not the only one whose value
changed.

The immediate read is immediate because it can be, which was measured rather
than assumed ; the entry below says what. The second is for what a device
derives from a write rather than what the write set — the remaining time, the
mode a unit locks itself into — and is the only half that needs a guard
against stacking, since the first goes through Home Assistant's own debouncer.

That is the vendor app's shape rather than its numbers — it polls every device
every five seconds, and only while somebody has it open. See the entry under
`hub.py` for what was read out of it.

### Neither plane is staler than the other, measured (22/09/2026)

`scripts/probes/probe_propagation.py` writes one capability and then watches both
routes until each agrees. Air circulation (102024) on ROOM_0 of the reporting
account, three rooms behind one HUB Navizone :

    wrote '1' on 1001, execution 18612101 -> state 3
      +0.0s  /capabilities(1001)='1'  setupviewv2 agreeing: [1001, 1002, 1003]

Both planes carried the new value on the first read after the execution
reported completion, and all three rooms flipped together. So :

- `setupviewv2` is not a cache that a write leaves behind. A write can read
  it, which is the difference between one request and one per device — seven
  on that account, against a `rateLimit` that reads 30.
- The vendor app reading `/capabilities` and never `setupviewv2` is not a
  freshness argument. The likely reason is payload size : the setup view is
  the whole account, and the app asks every five seconds over cellular.
- There is no per-device propagation to wait out. A household capability is
  already true of every room by the time the execution completes ; what the
  siblings lack is somebody to go and fetch it, which is what the write-time
  read is.

What this does *not* establish : one capability, one account, one moment. A
capability that reaches the hardware over a slower link may well behave
differently, and `PENDING_WRITE_GRACE` is still the guess it always was —
this measured the cloud agreeing, not the hardware confirming.

The account's own `rateLimit` reads 30 on the one account ever captured. It is
used as a ceiling in `poll_interval` and was never the source of a number here.

### `rateLimit` is read as requests per minute, as a ceiling only

Nobody knows what that field counts — `docs/api-surface.md` says so plainly —
but of the readings a working 60-second-per-device poll does not already
disprove, it is the strictest, and a ceiling wants the strictest. On the one
account ever captured it is 30, so it never bites ; it would on an account
that declares less than one a minute.

### One coordinator on a beat, and one per device pushed to from it

This used to be a coordinator per device, each fetching
`/magellan/capabilities/?deviceId=` for its own — N requests a minute for N
devices. The setup view answers for the whole account in one request
(`account.refresh_setup`), which is why the shape was worth changing : the same
budget buys N times the frequency, and the cost stops growing with the number
of devices somebody ticked at setup.

The hubs stay coordinators with no schedule of their own, which keeps every
entity a `CoordinatorEntity` of its own device — one device failing still shows
as that device failing — and leaves `async_request_refresh()` after a write
working as it did. `Hub._async_update_data` therefore runs only when something
asks, which is after a write : re-reading the whole account to confirm one
setpoint would be the wrong trade at that one moment.

The hubs are a constructor argument of `AccountCoordinator` rather than
something attached afterwards : a coordinator that polls before it knows who to
tell would spend a request and drop the answer.

### The account coordinator subscribes to itself

Nothing else ever does : every entity listens to its hub, and Home Assistant
books a coordinator's next refresh only while it has at least one listener.
Without `async_add_listener(lambda: None)` the interval is dead letter — setup's
one refresh runs and no poll ever follows it. This was live for three releases ;
`tests/test_polling.py` covers it.

### A rate limit backs off, it does not fail

Being asked to slow down is not the same as having failed, and marking every
entity unavailable because the account is a few seconds ahead of its budget
would be a worse lie than a value that is one poll old. The values stand, and
the next tick finds the backoff still holding and skips in turn.

`ConfigEntryAuthFailed` is the opposite case and passes straight through the
coordinator, which answers it by opening a reauth dialog and by not
rescheduling itself. `UpdateFailed` would only book another attempt with the
same rejected password.

### An account failure reaches entities through their hubs

The failure belongs to the account, and no entity listens to the account
coordinator, so `_publish_error` marks every hub instead.

### The away window is sent with the switch, never without it

Editing a date used to stage it and stamp the change, and the next refresh
more than 20 seconds later sent it : the setup's absence was PUT and the pair
(222/226) written, but the switch (152/227) never was. With the absence off,
that left the setup away and the device not -- a state the vendor app never
produces, and the one that "broke everything" when somebody set the dates
before turning the absence on.

So a window only ever goes out whole, through `Hub.set_away_mode` : the PUT
once, then on every device of the account that reports a switch, the pair and
then the switch. The switch, the `set_away_mode` / `clear_away_mode` services
and a date moved while the absence is on all go through it ; a date moved
while it is off stays on the hub for the switch to send, and a poll sends
nothing. The 20-second delay goes with the staging : it existed so both ends
could be set before either was sent, which is now what "off" means.

Every device and not just the one targeted, because the window is the
account's : a second device with its own switch would otherwise go on reading
off under a setup that says away. What was not captured is whether the vendor
app writes the second device's switch itself or leaves the cloud to ; writing
it is the side that cannot leave the two disagreeing.

A start still to come writes `2`, the rows' `value_pending`, and a start
already reached writes `1`, which is what the vendor app does. Measured on
the HUB Navizone (1758) and its three rooms, from a dump of 2026-09-28 : the
owner programmed an absence from the app alone, at 11:18 for a start on
30/09 at 11:28. The window (222) was written at 11:18:21, 152 went to 2 at
11:18:26, and every room's 100260 and 100261 followed a second later, 100261
at 2 too. A switch reading 2 counts as on for the pickers ; the away preset
and the stopped action wait for 1, since the unit runs until the start.

The same dump shows the rooms' 100261 at 2, so it is three states like the
switch rather than a flag : it reads as `off`, `on` or `pending` instead of a
binary sensor that said `off` for a programmed absence. The gateway's own
sensor gives the same three keys rather than the English words it used to
return untranslated, and both carry the `away_mode` state translations --
"Programmée" in French. An automation comparing the old "On" or "Pending"
has to compare the keys instead.

What was not seen is the turn to 1 when the start comes. The 2026-09-25 dump
fits it -- 152 and every 100261 changed eighteen seconds after its start --
but that absence had been touched from Home Assistant first, so nothing
here relies on the cloud doing it.

While the absence is on, the pickers follow the window the device reports
beside its switch, on every refresh. They used to be seeded once, from the
first sensor read, and kept whatever they held after that : on the same
dump, they showed a window that was not the one the device reported.

While the absence is off, a picker shows only what somebody picked : a date
not set or already past reads as unknown. It used to show a start of now, to
the minute, which on a dashboard read as an absence nobody had asked for
(2026-10-05). Turning the switch on still fills the gaps -- the start bumped
to the next minute, and two days after it when no end is later than it --
where it used to replace both ends as soon as either was missing, and send a
window already over as it was. Clearing the absence empties the pickers
again. The service refuses a window already over. While the absence is on,
both read as they are stored, since an absence under way began when it began.

### `modificationDate` reads as None rather than as 1970

Anything missing, unparsable or at or below zero comes back None. The field is
undocumented — there is no catalogue to check it against — so what it holds on
hardware nobody has captured is a guess, and a wrong timestamp on a dashboard
is worse than an empty one. A string is tolerated because `value` arrives from
this API as one.

`get_last_modification_date` takes the newest across the whole device rather
than one capability : the question it answers is whether the hardware is still
talking to Atlantic's cloud, and one capability can legitimately sit unchanged
for hours.

### The device lookup is a module function, not a method

`device_of` is read by eleven of Hub's methods and is deliberately not on the
class : the tests drive those methods unbound against a duck-typed stand-in
(`Hub.get_via_device(SimpleNamespace(...))`), which has no methods of its own.

### A write updates the local value only on a completed execution

A write that never lands has to leave the local value alone, and let the next
poll say what the device really did.

### A write that does not land says so

It used to return quietly as well : no session, a refused POST, an execution
ending in error or never completing all left the entity as it was, with an
INFO line in the log at best. A report on 2026-10-04 (HUB Cozytouch 1457, five
Fujitsu rooms) read as "every entity is there and none of them works" ; its
dump had every device at `isAvailable: false` and 218 at 4, the Navilink
interface offline. The commands were reaching a cloud that could not pass them
on, and nothing on the page said so.

So `Hub.set_capability_value` raises a translated `HomeAssistantError`, which
Home Assistant shows to whoever pressed, with one of three reasons :

| Key | When |
| --- | --- |
| `cloud_unreachable` | the account's session is down, so nothing was sent |
| `device_offline` | the write failed and the device's `isAvailable` is false |
| `write_not_completed` | the write failed on a device not known to be offline |

`isAvailable` only picks the wording. A write is still attempted on a device
marked offline, since the flag can lag behind a gateway coming back, and an
absent flag reads as unknown, never as offline. The account logs a warning for
each failure, with the HTTP status or the execution state, so a log carries
what the toast does not.

The absence is the one write that spans the account's devices, and it goes on
past a device that refuses : the others are still switched and refreshed, and
the first refusal is raised once they all have been.

What the cloud answers for a write to an offline device -- a refused POST, an
execution in error, or one left waiting -- has not been captured ; all three
end in the same refusal here.

### A write is its steps, carried out in one place

Writing was something each entity had to know how to do : one
`set_capability_value` per capability, in order, then one
`async_request_refresh`, at the end and nowhere else. Twenty-five sites in
nine files carried it (2026-12-13), and three failure rules had grown
apart from each other, each beside the one caller that needed it.

It is two things now, as on the Overkiz side (`overkiz/writes.py` and
`async_execute`) :

- **the steps**, `magellan/writes.py` : which capabilities a change
  writes and in what order, as a list, nothing sent. Four changes carry a
  decision and have a function : a setpoint under a programme, a fan or
  swing mode beside its switch, a preset, a fan's speed. A single write is
  a list of one, written where it is ;
- **the execution**, `Hub.write`, on the device's coordinator : the
  steps, one of three rules, then the read of the device, and through it
  the account's settle.

A rule says what a refused step does to the rest, and each is the one its
callers already had : `STOP` for nearly everything, `ALL` for a preset
(above, *A preset change writes every capability*), `TWICE` for an
override, as the app retries (*A setpoint under the programme is written
in the app's order*). The app
retries every write ; writing everything twice here would double the wait
on each refusal, fifteen seconds a time, and nothing measured asks for it.

`landed` is what the entity assumes once its writes went through -- the
preset it shows. It runs before the read because the read publishes the
entity, and the handler leaves some presets as it finds them.

Left out on purpose : the absence's mirror writes, which swallow their
refusals (the Navizone refuses them and still turns programmed) and would
be a fourth rule with one caller ; and a step naming a capability the
device does not list, which still returns without a word.

`Hub` is the device's coordinator, one per device whether a hub stands
before it or not ; the class is to be renamed in its own pull request
(maintainer, 2026-12-13).

### The device is read after a refused write too

A sequence that stopped at a refusal used to leave without a read : a fan
mode whose quiet switch was turned off and whose speed was then refused,
or an override started and its setpoint refused twice, left the card on
what it showed before, which the device no longer held. Only the preset
read back whatever happened. So `Hub.write` asks for the read in a
`finally`, under each of its three rules. It costs one GET on a path that
already failed.

Pinned by `tests/test_write_execution.py`, on a stand-in. The fake cloud
of `scripts/test_ha/` accepts every write, so no family shows it, and it
has been seen on no hardware (2026-12-13).

### The dump carries the last refused writes

The warnings above go to Home Assistant's log, and a report rarely brings
one : the issue template asks for the diagnostics dump, recent versions of
Home Assistant keep no log file on disk, and the log a reporter does copy is
cut to whatever they thought relevant. So the account also keeps the last
20 refusals -- when, which device and capability, the value sent and why :
the HTTP status, the execution's final state, or the polls it ran out of --
and the dump lists them as `writeRefusals`, oldest first.

Twenty is a session's worth of pressing a button that does nothing, not a
history ; it is in memory and starts empty at every restart. The warning is
still logged for each one.

### The dump carries every recent write, and what Atlantic answered (issue #236)

"Execution ended in state 4" was all two reports could say about a refused
write : #229's Alfea, flagged unavailable, and #236's of the same model,
flagged available (`isAvailable: true`, 218 = 0) and refusing 103 just the
same. The execution poll answers a whole object and only its `state` was
read ; nobody had ever looked at the rest, so whether Atlantic says why was
unknown.

So each refusal now keeps `answer` : every answer the execution polls got,
in order, or the body of a request that did not come back 201, cut to 2000
characters. And the dump gains `writes`, the last twenty writes landed or
not, the same fields plus `landed`, so one dump says whether anything at all
reaches a device -- the question #229 took three dumps and a day to settle.
A landed write keeps its answers too, as the baseline a refused one is read
against. It is the answer to our own command, so nothing in it is a
credential ; it is in memory, like the refusals, and gone at a restart.

### The diagnostics dump describes the account, not the hub that was asked

Every device the setup returns is listed, whether or not somebody added it,
because what a mapping needs first is the model ids a user actually owns — with
the capability ids to go with them, since the setup view carries a capability
list for every device on the account.

Those lists are all as fresh as each other now that the setup view is the poll :
a device nobody added is refreshed on the same tick as one somebody did, where
it used to hold whatever the last reconnect said. `isConfiguredHere` therefore
says which devices have entities and no longer implies anything about freshness.

Zones are skipped. They are not hardware anybody has to map, and a dump is read
to find hardware that is ; listing them put two capability ids that resolve to
nothing — one of them declined on purpose — in front of whoever reads it, which
reads exactly like work to do.

An entry with no hub at all -- an account driven over Overkiz alone, whose
first dump (2000.1.1b262, 2026-12-10) came without `setup`, `zones` or
`devices` -- is described the same way : `describe_account` asks
`Hub.get_diagnostics` on the account's behalf, and the dump no longer looks
for a hub to ask.

### The gateway link, and `via_device_id`

The API declares the topology itself : every room unit and thermal zone carries
the gateway's id in `masterDeviceId`. Home Assistant can only draw the link if
the gateway was added too, since a device here is registered under the subentry
it was added as — so `get_via_device` returns None for a gateway, and for a
child whose gateway nobody added. None rather than a guess matters : HA logs a
warning when `via_device` names a device that is not in the registry. The
registry-id spelling is covered under `__init__.py` above.

### The absence timestamps are plain unix time

The sensor used to add the offset the device reports (315) to the timestamp
and read the sum in Home Assistant's zone, which counts the offset twice for
anyone off UTC. A diagnostics dump of 2026-09-25 settles which reading is
right : the setup's own `absence.startDate` and the gateway's 222 hold the
same 1790238529 -- 10:28:49 in Paris, the morning it was set --
and the gateway reports 315 at 7200. The gateway's sensor showed 12:28 and
the room beside it, which reports no 315, showed 10:28. The timestamp is read
as it is, in Home Assistant's zone ; 315 is no longer read by the sensor.

### An absence stops an air conditioner, and the climate says so

During an absence the rooms of an air-conditioning gateway keep their mode
(7, 102020) and their effective mode (181) as they were -- measured on the
Navizone, 2026-09-25, all three rooms at 3 since the day before -- so the
action read from 181 said `cooling` for a unit the absence had stopped. When
the absence is under way (100261 at 1 on a room, or a switch at 1) on a
device that is air conditioning, or hangs off a gateway that is, the action
reads `off`. The mode stays : it is what comes back on the return.

Air conditioning is the `modelFamily` the API declares, on the device or on
its `masterDeviceId`, because a room slot declares none and nothing it
reports says what it holds. A heater is left alone : it runs its absence
setpoint (172) rather than stopping, and nothing captured says otherwise.

153 could not do this. It reads 0 on all three rooms and has not changed
since 2026-09-07 on the first of them, through a fortnight of cooling --
see the entry on 153.

### An absence shows as the away preset, on every device that reports one

What an absence does depends on the product -- an air conditioner stops, a
heater runs its absence setpoint -- so the action can only say `off` where
the stop is known. That it is away is true everywhere, and Home Assistant
has a place for it : the `away` preset. Any climate entity whose device
reports an away switch (152, 227) or a room's absence (100261) gets the
preset feature, and `away` is listed and selected while the absence is under
way, then withdrawn.

It is shown, not chosen. The absence is the account's, so a preset that set
it from one room would switch the whole house ; choosing `away` writes
nothing, and the switch and `cozytouch_cloud.set_away_mode` stay what set it. A
programmed absence (a switch at 2) does not show until it starts.

### An unset absence window reads as unknown, not as a word of our own

The pair reads `[0,0]` until somebody sets a window, and the sensor answered
that with the literal string "Undefined" — untranslated, so a French install
showed an English word, and a state a template had to compare against by
spelling. `None` is what Home Assistant already has for this : the frontend
renders it in the reader's language, `states()` gives `unknown`, and the
`unknown` / `unavailable` distinction other integrations rely on starts
working. The datetime entities on the same capability already returned None.

### What the vendor app does instead of a poll interval (22/09/2026)

Read from the decompiled Android app, in
`fr/modulotech/app/domain/GacomaPollManager.java`. There is no push : no
websocket, no server-sent events, no FCM message carrying a value. The app
polls, and it polls harder than anything Home Assistant would tolerate.

`startPolling` builds `Observable.interval(0L, 5L, TimeUnit.SECONDS)`. Each
tick maps every registered device to a `GET /magellan/capabilities/?deviceId=`
and merges them with `Single.merge`, so N requests leave together and each
screen is updated from its own reply through
`Listener.onCapabilitiesUpdated`. Three rooms therefore refresh one after
another in whatever order the cloud answers, which is what somebody watching
the app sees and reports as a value "propagating" from device to device.
Nothing propagates : three replies arrive.

`setupviewv2` is not in that loop at all. `GlobalRepositoryImpl.fetchSetupView`
runs at login and after a pairing, and never again. The app's live view is
`/capabilities` per device, which is the opposite of the trade this
integration made -- and for a reason:

`DefaultActivity.onPause` calls `stopPolling`, which disposes the
subscription; `onResume` calls `initPolling`, which re-registers every device
of the account and starts a fresh interval with an initial delay of zero. The
5-second beat exists only while somebody is looking at a lit screen, for the
minute or two that lasts. Home Assistant polls for months without anybody
watching, so the app's number cannot be copied -- only its shape : fast while
somebody is acting, cheap the rest of the time.

`POST /magellan/executions/refreshcapability` is the app's other lever and is
still unused here (`docs/api-surface.md`) : it asks the cloud to re-read one
capability from the hardware rather than waiting for the hardware to report.

## `custom_components/cozytouch_cloud/magellan/calendar.py`

### The program is a calendar

The program is what these devices are scheduled by — it keeps running when Home
Assistant is off — and it could only be read as seven strings, one per day,
formatted for a dashboard. `get_schedule` made it machine-readable ; the
calendar makes it a week you can look at, and something the `calendar` triggers
can fire on : "when the program moves to its next setpoint" is an event start,
which is the shape of an automation nobody could write before.

### The calendar is where the program gets edited

It was read-only at first, because an event has a start and an end while a slot
has only a start — the next slot is what ends it — and rewriting the following
slots looked like the wrong thing to do silently. `set_schedule` was the answer,
and a service call is not an answer for somebody looking at the week in a card.

So the calendar takes the edits, and the rule that was feared is stated instead:
an event is one slot, and the slot it needs after it. Creating an event drops a
slot at its start, and a second one at its end carrying whatever the day held
there — which is exactly the block that was drawn, and leaves the rest of the
day as it was. An event ending at midnight, or running into the next day, adds
nothing: the last slot of a day already runs to the end of it.

Deleting an event removes its slot, unless it is the day's only one : a day
keeps one setpoint, so that slot is retitled, never deleted. Moving an event off its weekday deletes it on the old day and creates
it on the new one — two writes, and two capabilities, which is what a weekday
is here.

The setpoint is read from the event title, since that is the only field the
calendar dialog offers : anything that parses as a number, so "19", "19 °C" and
"19,5" all land. A title with no number is refused rather than guessed at.

The week repeats, so every edit is permanent from that weekday on ; there is no
"only this occurrence", and `recurrence_id` and `recurrence_range` are ignored
for the same reason. Writing stays gated on `WRITABLE_PROGRAM_BLOCKS`, so the
hot-water block is still read-only until a capture confirms its encoding, and
`slot_limit` still caps how many slots a day may hold.

The entity's state is not the useful part : a program that covers the whole day
means `event` is never None, so the entity sits at `on` for good. What is
useful is the current event and the next one, which is what the card shows and
what an automation reads.

### A day need not start at 00:00 (issue #210)

`build_matrix` used to refuse a day whose first slot was not at 00:00, on the
reasoning that the hours before it would have no setpoint. Nothing measured it,
and the Cozytouch app disagrees : it writes such days and the devices run them.
Two programs, both written in the app :

| account | device | day | first slot |
| ------- | ------ | --- | ---------- |
| maintainer | Navizone room, Chambre enfant (heating) | monday | 00:15 |
| #210 | Naema 2 Duo 35 (heating) | every day | 05:00 |

So the rule was ours, and it locked those days out : the card refused any edit
to them, and the calendar could neither write them nor delete the midnight
slot of the others.

What holds before the first slot is read as the previous day's last setpoint,
carried over. That is what a week that repeats implies, and it is the only
reading under which the app's own programs are complete ; no capture has
timed the device across such a midnight to confirm it. `in_charge_at` and
`apply_period` take it as `carried`, the calendar runs a day's last event into
the next day's first slot, and the card's head and new slots use it too.

The rules that remain : a day keeps at least one slot, and no two slots start
at the same time.

### A calendar exists only for a block the device reports in full

All seven days rather than any : the mapping claims 196-209 wholesale, so a
device that has the block has every day of it, and a calendar built from a
partial one would show a gap where it should show a setpoint — which reads as
"nothing scheduled that day" rather than as missing data. The same rule gates
the per-day sensors arriving disabled, under `__init__.py` above.

### `CURRENT_EVENT_WINDOW` is a day either side of now

The last slot of a day runs into the next one, so the event in charge at 00:30
began yesterday. The window has to reach past now as well, since
`_events_between` takes a half-open range and would drop a slot starting
exactly on the boundary.

### Expansion is in Home Assistant's local time

The device stores minutes past midnight and nothing says which clock it keeps.
It reports an offset — the away-mode timestamps use it, and
`docs/architecture.md` records that path applying it twice — but no capture has
ever tied that offset to the program. Home Assistant's zone is the reading that
matches what the app shows for anyone whose house and hub agree, which is
everybody until somebody reports otherwise.

A slot runs until the next one, and the last of the day until the next day's
first slot, which need not be at 00:00 (see below), so nothing is left
uncovered. Expansion starts a day before the range asked for, since that day's
last slot may run into it. Events are selected by overlapping the
range rather than by being contained in it, because an event that started
before the window is the one running at its beginning.

The seven days are read once and not once per date, or a card asking for a year
would re-read and re-sort the same seven programs 365 times.

### An unusable slot is dropped, and the rest of the day still renders

A minute count past the end of the day, or a setpoint that is not a number.
Neither has been captured ; both are one bad matrix away from breaking every
event in the week. The temperature is carried as a float on purpose : the
summary formats with `%g`, and a value that arrived as a string — which this
API does — would raise there instead, taking the whole calendar with it.

`_slots_for` also sorts, though the device stores slots in order : an event list
built on that assumption without checking would put an evening setpoint in
charge of the morning.

### `heating` and `cooling` are the service's words

Kept so one vocabulary covers all three blocks. `capability.py` calls 203-209
the zone 2 program outside air conditioners, which is the same unresolved naming
`set_schedule` carries ; the program exists in both cool and heat, so nothing
here decides it either.

### The Alfea's program is a week of comfort periods (issue #229)

An Alfea Excellia Duo AI (model 73, productId 2) reports no setpoint block at
196 or 100320, so it got no calendar and `get_schedule` refused it. Its program
is elsewhere, in the shape the catalogue describes for 101-104
(`ROOM<n>_WeekProgrammingTimeSlot_<Heating|Cooling>`, "[0..6] of {Plage1,
Plage2, Plage3}, tPlage : {Hd, Hf}") : one capability for the whole week,
JSON, three periods a day, an unused one 00:00 to 00:00.

| id | program | zone | offered when |
| -- | ------- | ---- | ------------ |
| 103 | heating | 1 | 176 reads 1 |
| 104 | cooling | 1 | 190 reads 1 |
| 101 | heating | 2 | 189 reads 1 |
| 102 | cooling | 2 | 191 reads 1 |

The availability gates it because the dump reports all four weeks, the zone 2
and cooling ones included, on a one-zone heating-only unit ; only 176 reads 1.

**A period is comfort, the rest eco.** One reading supports it : the dump was
taken at 18:08 local, inside 06:00-22:00, and reads profile 1 (`comfort`) with
the control setpoint equal to the comfort one (58773 = 18, eco 41 = 19). So
an event is a period, titled "Comfort", and nothing is drawn outside them.
The title is ignored on writing : a period has no temperature.

A second Alfea of the same model (#236, 2026-12-01) reads the same way the
other way round : taken at 08:05 local, inside 06:10-09:00, with profile 1 at
1 and the control setpoint 17 at 20, the comfort one (58773 = 20, eco 41 =
18). It also says comfort starts before the period does : 17 moved at 05:18
and profile 1 at 05:37 for a 06:10 start, which reads as the heat pump
anticipating, so a period's start is when comfort is wanted, not when the
heating changes. That unit reports 103 with 176 = 1 and 190 = 0, so it gets
the heating calendar alone.

**Our writes never land.** The catalogue says the four are writable
(`accessType` 7), and 103 does move when the app edits it : on 2026-11-24
#229's reporter moved Monday's end to 20:30 from the app and 103 followed
(1795527516). Ours did not. Twice on #229 a write of 103 ended in state 4,
with the stored string sent back changed by one end time (821 characters
both times), and the same afternoon 86 = 1 and 184 = 0 never completed.
That device read `isAvailable: false` and 218 = 5 since March, which looked
like the cause, until #236's unit of the same model, reading `isAvailable:
true` and 218 = 0, refused 103 in state 4 three times (2026-12-03) and let
four writes of 184 run out of polls. Its owner then added the official
`overkiz` integration with the same account, and it drives the heat pump.

**The app writes the Alfea over Overkiz, not Magellan.** Read off the
Android app, 3.35.0 build 759 (2026-12-03) :

- the Alfea's devices (heat pump, zones, hot water) are all classes of the
  app's Overkiz layer ; its Magellan layer, the one behind every other
  device here, has no heat pump at all ;
- a zone saves a day of its program as the Overkiz command
  `setTimeProgramById`, sent to the device's `deviceURL`, with two
  parameters : the program id, and the week as a string in exactly the
  shape 103 holds (seven `{day: [three {start, end}]}`) ;
- the id is the one `core:ActiveHeatingTimeProgramState` names
  (`core:ActiveCoolingTimeProgramState` in cooling), and the weeks are read
  from `core:TimeProgram1State` to `core:TimeProgram4State` ; which of them
  103 mirrors is not known ;
- the app's own `writecapability` sends the same body as ours, so the
  request is not what is refused ;
- the account carries no flag saying it has Overkiz devices. The app loads
  both setups and a device is written where it came from ; its setup layer
  also lists Overkiz products that can migrate to Magellan, which reads as
  the Alfea being half-migrated : mirrored into 101-104, driven over
  Overkiz.

So 101-104 are a mirror on this device, and Magellan cannot write them.

**Read-only, and not over Overkiz.** Writing through Overkiz would mean a
second plane : the JWT from `magellan/accounts/jwt` and `enduserAPI/login`
(401 on an account with no Overkiz device, see `docs/api-surface.md`), a
`deviceURL` matched to a Magellan `deviceId` by a rule nobody has measured,
and a program id whose link to 101-104 is unknown, all of it unverifiable
without an Overkiz account. The maintainer declined it (2026-12-03) :
Overkiz is the legacy plane, and the official integration covers it. So the
calendar takes no edits, the card shows the periods and says to change them
from the app, `set_schedule` refuses the device and points at the app, and
`set_periods`, which #230 had added, is gone. The 184 preset writes that
also never land are left as they are, for lack of a decision.

Reopened on 2026-12-10, reading first : *The Overkiz setup in the dump*.

**A period ending at midnight** reads as running to the end of the day : the
device's empty period is 00:00 to 00:00, so 20:00 to 00:00 can only mean
that.

`get_schedule` answers such a device with `periods` instead of `days`, a
different key so nothing reading slots mistakes one for the other. The card
reads which key came back ; reading `days` blind, it threw on an Alfea
before this. The four raw sensors are named and go diagnostic, off by
default, as the per-day sensors did once a calendar covered them.

## `custom_components/cozytouch_cloud/account/account.py`

### The account owns the session, the token and the setup view

Everything a Cozytouch account declares — the token, the household, the zones,
the list of devices — is the same answer whatever device is asking, because
`setupviewv2` describes the whole account and not the device that fetched it.

This lived on `Hub`, which meant one config entry per device also bought one
session, one `POST /users/token` and one `GET setupviewv2` per device : a
gateway plus four units cost five logins for four copies of the same payload.
Worse, the state it filled in sat on the `Hub` *class* for a while, so the hubs
overwrote each other and the last one to connect won —
`tests/test_regressions.py` still pins the fix. The state was always shared ;
owning it in one object says so, and lets the shape be checked.

The per-device half stays on `Hub` : which capability ids that device reports,
what they mean for its model, and the targeted fetch that confirms a write.

The session is Home Assistant's own and not one of ours : it is closed when Home
Assistant stops, so there is nothing left to leak when a setup fails and the
account it built is discarded.

### A confirmed write outranks the setup view for a minute

Every platform writes a capability and then asks the coordinator to refresh, so
the entity shows what the device now reports rather than what it was asked for.
The two do not happen in that order. `writecapability` returns an execution id,
`_await_execution` waits for the execution to report completion — and
`setupviewv2` still answers with the old value for a while after that. The poll
replaces the capability list in one go, so the value that was just written is
overwritten by the stale one, and the entity goes back to where it started
until the next poll a poll interval later.

Toggling air circulation on a room air conditioner shows it plainly : the
switch reads on, then off, then on again thirty seconds later. Reported on
model 557 on 2026-09-13, against 2026.9.8.

So a write the cloud confirmed is held in `_pending_writes` and re-applied
after each poll, until the setup view reports the same value — at which point
the entry is dropped and the API is the source of truth again. It is a
tiebreaker, not an override : nothing is held that the API has agreed with, and
a value changed in the Cozytouch app still wins the moment the hold is gone.

`PENDING_WRITE_GRACE` is 60 seconds, which is a guess. Nothing measured how
long the propagation actually takes ; the number only has to outlast it while
staying short enough that a write the cloud accepted and then quietly ignored
stops being shown as the truth. Two default poll intervals is the reasoning,
and the only evidence is that the flicker is gone at that value.

The alternative was to drop the refresh that follows each write, which is a
smaller diff — thirteen deletions. It was not taken because the refresh is what
brings the *derived* values along : the remaining time and the mode the unit
locks itself into while air circulation runs are not what was written, and
nothing else would fetch them for a poll interval.

### `connect()` is idempotent, and a failing login is not collapsed

`online` is the whole reconnect mechanism, and every hub on the account flips it
and calls `connect()`. Re-checking it once the lock is held is what keeps a
*successful* reconnect from costing one login per device — five coordinators on
one beat make one request.

A failing one is deliberately not collapsed : a failure leaves `online` False,
so each waiter in turn takes the lock, sees that, and tries again. That is right
for a network failure and wrong for a refused password, which no number of
attempts fixes and which repeated *failed* logins could get an account locked
out for. So `InvalidAuth` is the one exception `connect()` does not fold into
`online = False` : it propagates, and `connect_or_auth_failed` turns it into
`ConfigEntryAuthFailed`, which Home Assistant answers by opening the reauth
dialog and by not rescheduling the coordinator that raised it — "ask once"
rather than "retry the rejected password every minute for as long as the
installation runs". `tests/test_reauth.py` pins the one-retry-per-waiting-hub
limitation that is left.

### A 429 backs off without dropping the connection

`_note_rate_limited` deliberately does not touch `online`. Most other failures
here drop the connection so the next poll re-authenticates, which for a 429 is
exactly backwards : the token is fine, and reconnecting spends a
`POST /users/token` and a `GET setupviewv2` on an account that just asked for
*fewer* requests. Repeated failed logins are also the one thing that can lock an
account out, so answering a throttle with a login loop is the worst move
available. The backoff is checked before the lock and before the login for the
same reason.

`RATE_LIMIT_BACKOFF` is 300 s and is a guess : Atlantic has never been observed
sending a 429, because nothing in the integration used to recognise one. It is
deliberately long — the cost of waiting five minutes too long is stale values,
the cost of waiting too little is being throttled for good. `Retry-After` is
read as seconds per RFC 9110 ; the HTTP-date form no gateway here sends falls
back to the default rather than throwing inside a poll.

`RATE_LIMIT_HEADERS` are logged rather than parsed, at warning level on purpose.
WSO2 API Manager, which `docs/api-surface.md` identifies as the gateway, is the
likely source, and those headers are what would say what the limit actually is —
the one thing no capture has ever established about `rateLimit`. The first
person to see a 429 is holding the only evidence there is.

### An unanswered request keeps the session, and the values for ten minutes

On 14 December 2026, from 09:15:46 to 09:24:51, Atlantic's backend timed out
and answered 504 behind its gateway : the gateway itself answered at once (401
without a token), the official app showed a server error, and the status page
had the same view. Every failed poll here dropped `online`, so each next one
was a `POST /users/token` and a `GET setupviewv2` -- a login every 75 seconds
into a cloud that was down -- and every entity went unavailable on the first
miss. #307 asked for the same three things this does.

A 5xx, a timeout or no connection now goes through `_note_outage`, which leaves
`online` and the token alone, as a 429 does : nothing says the session is the
problem, and a login is the one request that can lock an account. It waits
`OUTAGE_BACKOFF` before asking again -- 60, 120, 240, then 300 s, spread by a
tenth either way so installations that failed together do not come back
together -- and `connect()` honours the same wait, so a token that expires
mid-outage does not restart the loop. A 401 still drops the session and
`invalid_grant` still asks for reauth ; a 5xx from the login is an outage, never
a refused password.

The entities keep their last values for `OUTAGE_GRACE`, ten minutes counted from
the last setup view read rather than from the number of failures, so a long
outage cannot be held by failing slowly. Ten rather than the five #307 offered :
the one outage measured lasted nine. Nothing is held when nothing was ever read,
which is a start during an outage. Past the grace every device goes unavailable
as before. Writes are untouched : a value held is never a write confirmed.

The `Cozytouch` connectivity sensor turns off at the first failure, though the
other entities hold, and carries the count, the last error, since when and the
next try as attributes ; the dump carries the same under `outage`. The log
says it twice per outage, when it starts and when Atlantic answers again.

The `atlantic_outage` repair is raised only when
https://status.cozytouch.workers.dev agrees the outage is Atlantic's : a poll
that fails alone could be the installation's own network, and telling somebody
Atlantic is down when their router is would be worse than saying nothing. The
page is the maintainer's own unofficial probe (a Cloudflare Worker that signs
in and reads a setup every minute). It is asked only while polls fail, at most
every `STATUS_INTERVAL`, and its silence costs nothing ; the notice goes at the
first successful poll. `tests/test_outage.py` pins all of it.

### `invalid_grant` is the only answer that means the password is wrong

OAuth2 spells it that way and Atlantic uses the standard spelling. Anything else
malformed is a bad response, not a bad password : telling somebody their
password is wrong because the gateway hiccuped sends them off to reset a
password that was fine.

### The login carries the app's scope, on a tester's build

gduteil/cozytouch#224 (2026-12-04) : two accounts the app logs into, a
water heater on its own Wi-Fi each (an Egeo 200L, an Austria Email Explorer
Evo 3), are refused `invalid_grant` here, by the official `overkiz`
integration and by Homebridge's TaHoma plugin, which all send the request
this file sends. The maintainer's account still logged in on 2026-12-01
(the `Catalogue` job), so the endpoint refuses some accounts, not all.

The Android app (3.35.0, on Google Play since 2026-11-25, read 2026-12-13)
still posts `/users/token` with the password grant and the
`GA-PRIVATEPERSON/` prefix, the address as typed. One field differs : its
scope is `openid device_<unix seconds>` where ours was `openid`. Its Basic
credential comes out of a native library and was not read, so whether it is
ours is unknown, and is the other thing that could differ.

`token_form` sends the app's scope. Unproven : it is tried on a build dated
2000 by whoever is refused, and has been sent to no account yet, a working
one included. `scripts/_atlantic.py` keeps `openid` until this is settled.
A refusal is logged with what `login_report` gathers, since the dialog
alone cannot tell a refused account from a mistyped password, and a refused
account has no entry to take a diagnostics dump from. It is made to be
pasted into an issue : the address is masked and no token is in it. Beside
the status and the endpoint's description it says which scope was sent and
which was granted, the one thing a login that works can say about
`device_`, and whether the address was typed with capitals, spaces around
it or a plus, which the app sends as typed and is the cheapest other
difference between two accounts. A login that works logs the same line at
debug.

### The setup view is the poll

The same request `connect()` makes, called on a beat rather than once : it
carries a capability list for **every** device on the account, so one request
refreshes the whole account where the per-device route refreshes one device. It
also carries `absence`, which lives nowhere else — an away window set in the
Cozytouch app used to wait for a reconnect to be seen.

What it does not carry is proof of being as fresh as
`/magellan/capabilities/`. The two are the same three fields and the integration
has always built its entities from this payload at startup, but nobody has
compared their latency. `modificationDate` is in both and read by neither, so
the measurement is there to be made — `scripts/probe_api.py --cadence` makes it.

`last_poll` moves only on a success : a skipped or failed poll leaves it
standing, which is what makes it readable as "how old is what the entities
show".

### An expiring token just drops the connection

There is no separate retry loop anywhere : flipping `online` is how every
failure path here asks for a reconnect, and an expiry is another one, seen a
minute early.

### `API_DECLARED_FIELDS` are carried, not read

Nothing decides anything from them. They are carried because a diagnostics dump
is what a mapping gets built from, and the vendor's own name and family for a
model the table does not know is the first thing worth having. On the one
account these were read from, only the gateway carries a real `longName` and a
`modelFamily` — its children report an internal name or a literal `---`, and the
name the user actually typed is `customName` — so what other product families
put here is still open.

`SETUP_WRITABLE_FIELDS` is the subset the away-mode PUT has to send back :
`absence` is what the call is for and `id` addresses the resource, so neither
belongs in the body.

### The setup view refreshes every device, not just the one that asked

It carries capabilities for all of them, and this used to drop all but one —
which cost the account a per-device poll before its entities could be built, and
left a diagnostics dump describing the hardware nobody has mapped yet without
the capability ids that are the whole point of the dump. Zones and
`API_DECLARED_FIELDS` are refreshed on every view rather than set once at
creation, for the same reason : `isAvailable` moves as a device drops off its
gateway, a renamed zone has to reach the entity names it feeds, and a device
renamed in the app should not keep its old `longName`.

### A write waits for its execution

A write is not fire-and-forget : the POST answers with an execution id, and the
state of that execution is polled — once immediately, then up to fifty-nine more
times two seconds apart (`EXECUTION_POLLS`, `EXECUTION_POLL_INTERVAL`) — until it reports 3. Returning False means the local value must
stay as it was, and the next poll will say what actually happened.

A write is attempted even while the account is backing off from a 429, unlike
the polls : somebody just pressed a button, and refusing to send it because a
*reader* was throttled would be a worse answer than letting the server refuse
it. A 429 here still arms the backoff, so the readers learn from a write's
rejection. The execution loop is the burstiest thing the integration does — up
to sixty requests in two minutes for one button press — so it is the
likeliest place to meet the limit, and the last place to keep hammering after
meeting it.

It used to give up after six polls, five seconds. Issue #237 (Sauter Malao
Auto, Ipala and Asama/Alutu behind a CozyBox, 2026-12-01) had 19 of 27 writes
reported as not carried out, about half of which were applied a few seconds
later : the cloud there routinely confirms after the window closed. Fifteen
polls a second apart was the maintainer's first choice, not a measurement. The reporter's dump
after a round of tests on the beta then listed twelve refusals and not one
was a timeout : all twelve were 159 answering 403 (see *Leaving an override
writes 157 alone*). That refusal is what made the writes before it look
failed, so the six seconds were probably never the cause.

It is now sixty polls two seconds apart, two minutes : what the Android app
3.35.0 waits (`WriteCapabilityUseCase.awaitDoneExecution`), by the
maintainer's call to do as the app does, for every device (2026-12-04). The
cost is the wait before an error shows : two minutes for a write that
really failed, four with the retry of an override step.

A write's requests, its POST and its execution polls, get `WRITE_TIMEOUT`,
60 seconds, where every other request keeps 30 : one timed out at 30 on
issue #237 (2026-12-04, the 157 of an override). 60 is the app's OkHttp
connect and read timeout (3.35.0).

`fetch_capabilities` raises rather than returning a sentinel : the caller is a
coordinator, and an empty list is a legitimate answer that must not read as a
failure. Every failure but a 429 also drops `online`, which is what asks for the
reconnect.

### The absence window is a setup resource

Away mode is the one feature that is not a capability write alone : the window
lives on the setup, a resource of the account rather than of a device, which is
why it is on the account and not on the hub.

Once the setup has taken the window, a device refusing the 152/222 (or
226/227) writes that mirror it is logged, not raised. On 2026-10-05 the HUB
Navizone (1758) answered 403 on 152 and "state 4" on 222, three presses in a
row, and each press showed an error -- yet the setup had the window, and the
next poll read the absence as programmed. Turning it off went the same way.
The refusals still land in the diagnostics dump. Only the Navizone was seen
doing this ; a device that only switches through its own capability would
now fail silently, and the next refresh is what shows it.

### Zones are not offered when adding devices

A THZONE is one zone of a ducted heat pump, not hardware : it reports no climate
capability, no setpoint, and two ids that resolve to nothing, so adding it would
create a device with an empty page behind it. The model comes from the table
rather than from the `modelInfos` filled in when a device first appeared — the
same lookup every other caller makes, and the name a zone is recognised *by* can
change under a cached one. The raw setup view still holds the zones, and the
`dump_json` option writes it out.

`get_unmapped_models` runs over the whole account rather than one device : the
setup view lists them all, and one report that covers everything is one issue
for the person who has to write it. It goes through the name-aware lookup too,
or a THZONE reads as an unknown product and the repair asks for a dump about it,
once per zone.

### A zone with no name reads as None, not as its id

Every caller puts the result in front of somebody — a device name, a line in a
diagnostics dump — and `Zone (1030104)` is a worse name than no name at all :
the id is ours to join on, not a room anybody recognises. The callers decide
what to show instead.

### Three exception types, because they want opposite handling

`CannotConnect` is retried until the network comes back ; `InvalidAuth` never
resolves without somebody typing a new password. `CozytouchRateLimited` is a
subclass of `CozytouchApiError` so a caller that only cares that the call failed
keeps working ; what it adds is `retry_after`, and what it does not do is touch
`online`.

## `custom_components/cozytouch_cloud/repairs.py` and `diagnostics.py`

### Why the integration asks, rather than waiting to be told

A device the model table does not know still gets entities — the generic
capabilities work — but the specifics are missing and its name reads
`Unknown product (…)`. The user has no reason to connect that string to anything
they can do about it, so the fix always depended on someone thinking to open an
issue and attach a diagnostics dump. The repair asks at the one moment it is
obvious the mapping is missing, and hands over a report that is already written.

The dump is the same information one click away from the integration page, with
the account details already taken out. Asking for it by hand cost the reporter
an option to tick, a log file to find and a JSON to redact, and that is where
most reports stopped.

### The form requires screenshots of the app

The report used to ask for two things, the ids and a diagnostics dump, and
describe what the app offers in prose. Both are what a device *reports*, and
neither says what a person can actually do with it. The mapping has to say
which raw value is which mode, and whether a capability is worth an entity at
all -- and a device reporting a capability does not mean the app exposes it.

Guessing from the numbers has been wrong more than once. Room units behind a
Navizone report an eco capability the app never shows, and were offered one
for months. A heating circuit slot shipped as a towel rack (issue #93) on a
guess nobody could check. In both cases the app's own screen would have
settled it in a glance.

So the form asks for three screenshots and makes them required: the home
screen, which is the only view of how the appliance is grouped and named --
one appliance often reports itself as several devices, and nothing in the API
says which of them a person is meant to see ; each device's own screen ; and
the screens behind it, the mode picker, the schedule, the settings.

The field itself says the three and one line of why, and nothing more. A form
nobody finishes reading is a form nobody fills in, which is the whole of what
it has to avoid ; the argument above is the reason it is required, not text to
put in front of somebody who is already reporting a bug.

The repair dialog says three things rather than two to match, in all six
translation files. It is the dialog that gets read, the form that gets filled,
and one contradicting the other costs the round trip the form exists to save.

### One report per account, covering devices nobody added

`_account_report` reads one account rather than scanning the entry store, and no
longer depends on which devices somebody added : the setup view carries a
capability list for every device on the account, so an unmapped model
contributes its capability ids whether it has a subentry or not. That used to be
the half of a report that was missing exactly when it mattered — hardware nobody
has mapped is hardware nobody has added yet. Any hub answers for any device on
its account, since the mapping is keyed on the model.

Several devices can share one unmapped model, and a silent one must not
overwrite what a talkative sibling reported.

Likewise one dump per account, covering every device the setup view returned. It
used to take one dump per device, which is a file per device to find, download
and attach for a report that needed all of them.

### The report URL carries ids and nothing else

Deliberately only the model ids and the capability ids nothing names : those are
what a mapping is built from, and they say nothing about the household. Values
stay out — among them the wifi SSID (219) and the gateway serial — and so does
the device name, which people call after a room or a child. A URL is clicked
without being read. The dump the form asks for carries all of that, stripped,
and is attached knowingly.

The query keys after `template` are the ids of that form's fields, which is how
GitHub fills them in. Renaming one in `.github/ISSUE_TEMPLATE/` breaks the link
quietly — it just arrives empty — so the two move together, and
`tests/test_repairs.py` checks that they still match.

### The issue is keyed on the model, and asked once

A pair of identical towel racks asks once, which has to be recognised while
walking the account rather than left to the issue registry to overwrite : the
second device would replace the first one's name and ask about the same mapping
twice. `REPORTED_MODELS` is written by the fix flow and read on every setup,
across every entry — the model stays unmapped until a release maps it, so
without it the issue would come back at each restart at someone who already did
their part, and one report speaks for whoever else owns the same hardware.

The issue is cleared on the way through as well as raised : a release that adds
the mapping is the expected end of it, and the setup that follows the update is
where that shows.

The report is read when the dialog opens rather than stored on the issue, so a
device that gained a capability, or an entry added since, is in what somebody is
about to send. Answering it closes the repairs raised for the other models it
covered ; the one the flow belongs to is deleted by Home Assistant.

### Thermal zones are asked about too

Nothing separates a zone from a real device nobody has mapped yet : the
gateway's id sits in `masterDeviceId` on both, and `modelFamily` is null on
both. Any rule would be a guess, and the two ways of being wrong do not cost the
same — a zone reported is an issue closed in seconds, a real device silenced is
someone never finding out why their hardware is half-supported.

### The dump marks a device driven over Overkiz by its `deviceUrl` (issue #252)

Nothing in the setup view says a device is driven over Overkiz. The Alfea of
#229, #231 and #236 and the Naema 2 Duo 35 of #252 look like any other
device there ; what gives them away is their controls (86 and 107106 null on
all four, 7 and 184 too on the Naema) and their writes, refused or never
completing. The app drives them over Overkiz and Magellan holds a mirror :
*The Alfea's program is a week of comfort periods*.

The consumption endpoint does carry the mark. On those four reports a
series names the device, by `deviceId`, and carries a `deviceUrl` -- what the
app addresses an Overkiz command to. On the accounts driven over Magellan
alone that answered (#237, and `mmnlfrrr/cozytouch`'s Duralis capture,
`tests/fixtures/consumptions_daily.json`) both are null : one series for the whole setup. #252's answer also names a
second device, 27400878, that the setup view does not list at all ; its app
shows a "Salle de Bain" the dump has no trace of.

Two limits, which is why the mark only informs and changes no control :

- the dump used to redact the whole URL, so nobody has seen its scheme.
  `io://` would be Overkiz's radio protocol, and settle it ;
- no Magellan device has been seen with a series of its own, so a null URL
  there may be the series' shape rather than the protocol.

So `account.device_urls` reads the mark, and the dump carries it under
`overkiz` : by device id, the URL with its gateway redacted and its address
replaced by a number (*The Overkiz setup in the dump*), and whether the
setup view lists the device. The answer itself keeps `deviceUrl` redacted.

**A repair points at the official integration.** The maintainer's call
(2026-12-07) : a device someone added here that carries the mark gets a
warning, `overkiz_<subentry>`, in as few words as it takes : Atlantic runs
two protocols, the device seems to be on the one the official `overkiz`
integration uses and may not work here, so use that one -- with a link to
it. The planes and the mirror are for this file, not for the notice. That is what #229 and
#236 were told by hand, and what their owners did. Not fixable : nothing
here settles it. It is raised and cleared on the same sweep as the
faults, so it goes by itself if the mark does. A device the setup view
does not list gets none : nobody added it here. The controls stay as they
are ; making them read-only waits for a report showing the scheme. The
first one came on 2026-12-10 : `io`, and the URL is the Overkiz device's
own (*The Overkiz setup in the dump*).

### The app drives the PassAPC products over Overkiz alone

Read off the Android app, 3.35.0 build 759 (2026-12-10), where the previous
entry had only the consumption series to go by :

- its `ProductType` gives `productId` 1, 2 and 3 -- `PASS_APC_BOILER`,
  `PASS_APC_HEAT_PUMP`, `PASS_APC_HYBRID` -- no widget name, and the factory
  that builds a Magellan device from a setup-view device builds the unknown
  device, a class with no feature at all, for a type without one ;
- its Magellan poll skips the unknown device by class ;
- the Magellan copy is still counted : the settings screen compares the
  Magellan devices of those three types with the Overkiz heat pumps and
  says equipment is missing when there are fewer.

The dumps agree : #252's Naema reports `productId` 1, #229's Alfea 2. So
`model.driven_over_overkiz` answers from the `productId`, which every setup
view carries, where the series' `deviceUrl` needs a meter.

Limits : one version of the app, and the three PassAPC types only. A device
driven over Overkiz need not show in the setup view at all : the first
tester's account, an Alfea Extensa behind a Cozytouch V2 (2026-12-10),
lists no device there. The repair above still goes by the series. The
Magellan entities of these devices were first kept, for the setpoints
#252's reporter writes through them ; they now go as soon as the Overkiz
side shows the account (*The Overkiz devices show as entities,
read-only*).

### The Overkiz setup in the dump

The maintainer reopened Overkiz on 2026-12-10 : reporters on that side
(#229, #236, #252) find the official integration short of what the app
does. It has no entity for `AtlanticPassAPCBoiler`, no program, no dated
absence, and its tracker held 33 open issues that day, some 14 of them
Atlantic's. The first step reads and writes nothing.

**What is read.** When a dump is taken on an account listing a PassAPC
device, and only then : `GET /magellan/accounts/jwt` with the token the
account holds, `POST login` on `ha110-1.overkiz.com` with that JWT, `GET
setup`, `POST logout`. No password is sent, so a refusal cannot count
toward a lock, and nothing is retried. Each
step's status is in the dump under `overkizSetup`, with the server's error
code and not its sentence. An account whose devices are all of another kind
reads `null` there and is never asked : the maintainer's Navizone gets a 401 from that server
(`docs/api-surface.md`).

**An account listing no device is added all the same.** The first tester's
setup view came back with a setup and no device, and the flow ended on
"this account reports no device" : no entry, so no dump, for exactly the
account the read was written for. The flow now shows one step saying the
devices may be on Overkiz, and adds the account without a device ; its dump
asks Overkiz as a PassAPC account's does. Such an entry polls an empty
setup view ; its entities are the Overkiz ones below.

**A session of its own.** The login answers with a cookie and the read
needs it. Home Assistant's shared session keeps one jar for every
integration, so the read runs in a session made for it and detached after.

**A whitelist.** A setup carries the address, the gateway's serial, the
names people gave their devices, the network's name. The description keeps
named fields only, so what the server adds tomorrow stays out : per gateway
its type and state, per device what it is (`controllableName`, `widget`,
`uiClass`), its commands with their parameter counts, the states it
declares, and its states and attributes by name. A state whose name says it
identifies something reads redacted, and so does every value of the
gateway's own `internal://` components.

**An address becomes a number.** `io://<gateway>/<address>#<part>` : the
gateway is a serial and the address names the hardware, but the part is
what says the zone from the tank, and the address what says they are one
appliance. So the gateway is redacted and each address is numbered in the
order the setup lists it. The series under `overkiz` take the same numbers,
which is what says whether a Magellan device and an Overkiz one can be
matched by that URL.

**What the first account answered** (2026-12-10, an Alfea Extensa R32 behind
a Cozytouch V2, build `2000.1.2b260`). Login and setup both 200, on an
account whose setup view lists no device. The series' URL is the heat pump's
own : device 791139, which the setup view does not list, reads
`io://…/3#1`, and `#1` of address 3 is
`io:AtlanticPassAPCHeatPumpMainComponent`. So the match holds on one account
and the scheme is `io`, the two limits the mark's entry left open.

One address carries the whole appliance : the main component (`#1`), the
outside temperature (`#3`), three energy meters in Wh -- total, heating,
cooling (`#4`, `#6`, `#7`) --, one zone
(`io:AtlanticPassAPCHeatingAndCoolingZoneComponent`, `#8`) and its
temperature (`#9`). No hot-water part : `io:DHWAvailabilityState` reads
`unavailable`. The four `core:TimeProgram<n>State` are a week in 103's own
shape, a list of days each holding three `start`/`end` periods, and the zone
names the one it follows per season (`core:ActiveHeatingTimeProgramState`).
The absence is dated on the main component, the override and the comfort
and eco setpoints are on the zone.

Limits : one account, one zone, no tank. Nothing was written.

### The Overkiz devices show as entities

The tester's account had an entry and nothing on it : the dump read his
heat pump and Home Assistant showed none of it. The maintainer asked for
the entities on the same pull request (2026-12-10).

**Two devices, as the app draws two tiles.** His app shows the heat pump
and "Zone 1". So a device whose `uiClass` is `HeatingSystem` is a Home
Assistant device, the zone reached through the heat pump ; every other
part of the address is an entity under one of them. The temperature
sensor that follows a zone (`…ZoneTemperatureSensor`, the part after it)
is the zone's, which is the rule the official integration applies ; the
rest are the heat pump's. The gateway's own components make nothing.

**`HP_Actuator` is the server's placeholder.** The tester's heat pump came
out under that name (2026-12-10, build `2000.1.3b260`) where his app says
heat pump ; his zone carried its own. A main component labelled exactly
that takes a translated name from `io:PassAPCProductTypeState` -- heat
pump, boiler, hybrid -- and any other label is kept, so a name somebody
chose is not overwritten. Only the heat pump's placeholder has been seen :
a boiler's or a hybrid's may differ, and then shows as the server gives it.

**Entities by state name, not by device model.** A state that reads makes
its sensor wherever it is : the operating mode, the zone's heating and
cooling mode and profile, its setpoints, the temperatures, the error code.
An enumeration offers the values the device declares, in snake case for
the translation files. A meter makes a sensor only where its
`core:MeasuredValueType` says Wh or kWh ; the three seen are named by a
word of their `controllableName`.

**The zone is a climate entity.** It first offered nothing -- the one mode
it was in, no feature -- and still does for a zone declaring no command.
What it writes is the next entry. The setpoint sensor beside it dates from
then, when Home Assistant dropped the setpoint from a climate entity
without the target-temperature feature ; it stays, since an id that goes is
a history that goes.

**One read a minute, in a session kept open.** `GET setup/devices`, every
60 s, the Magellan default. The session is opened at the first read and
again, once, when the server answers 401 ; each login asks Atlantic for a
fresh JWT. A refused login stopped the beat until the entry was reloaded ;
it is now left alone for an hour (next entry). A first read that fails leaves the entry without an Overkiz side rather
than failing it -- the maintainer's Navizone is refused there and must
load as before. A minute of that read turned out not to be tolerated,
or so two failures suggest : the list is now read once a session (*The
devices are listed once a session*, below).

**Identity.** The registry's identifier and each unique id are the device
URL, as in the official integration ; it holds the gateway's serial, so it
stays out of the dump, where addresses are numbered.

Limits : built from one account's dump and seen only against the fake
cloud, which answers a made-up setup in that shape. The tester saw his two
devices and their entities on `2000.1.3b260`.

**One device, one protocol.** A PassAPC account can list the device in the
setup view too, and somebody may have added it : #252's Naema, #229's
Alfea, one Magellan device each with `productId` 1 or 2 and nothing
hanging off it. Shown from both sides it would be two sets of entities for
one appliance. The maintainer's call (2026-12-10) : no transition and no
option. Once the Overkiz read holds a tile, every subentry whose device
`model.driven_over_overkiz` names is removed at setup, with a line in the
log ; a device of another kind stays, so a mixed account keeps each on its
own side. The rule is the device's own `productId`, the app's.

What that costs, knowingly : #252's reporter wrote his comfort and absence
setpoints through the Magellan entities, and loses them until the Overkiz
side writes. The entities' ids and history do not carry over.

**Not offered either.** The picker no longer lists a PassAPC device, when
an account is added or a device later : it could not know whether Overkiz
answers, so it offered a device the next setup removed. An account whose
only device is one lands on the step for an account listing none. The
cost : where the Overkiz server answers nothing for such an account, the
device shows nowhere, instead of half-working from the Magellan side. One
already added stays until an Overkiz read shows the account.

**Two halves that do not import each other.** `overkiz/` names its devices
itself and reads none of the Magellan tables ; the Magellan half reaches in
from the files the test lists. `tests/test_repo_rules.py` holds both
directions. No dependency on `pyoverkiz` : Home Assistant pins the version
its own integration needs, and three requests do not need a library.


### A zone and the heat pump are written as the app writes them

The maintainer asked for the writes next (2026-12-10). The sequences are
the Android app's (3.35.0), read in its PassAPC zone and heat pump classes
rather than copied from the official integration, which differs in places.
Read, not captured : no command of ours has reached a real device yet.

**A zone follows the heat pump.** The app picks the heating or the cooling
commands from the main component's `io:PassAPCOperatingModeState` : heating
for `heating`, cooling for `cooling` and `drying`. So the climate entity
offers off and that one side, never both ; with the system stopped it
offers off alone, and reads off whatever its own switches say.

| Change | Commands, in order |
| ------ | ------------------ |
| off | `set{Heating,Cooling}OnOffState off` |
| on | the same, `on` |
| prog | the switch `on` if the zone is off, then `setPassAPC{Heating,Cooling}Mode internalScheduling` |
| comfort | the switch `on` if off, then the mode `comfort` |
| setpoint, override running | `setDerogatedTargetTemperature` |
| setpoint, mode `comfort` or `manu` | `setComfort{Heating,Cooling}TargetTemperature` |
| setpoint, mode `eco` | `setEco{Heating,Cooling}TargetTemperature` |
| heat pump's mode | `setPassAPCOperatingMode` `stop`, `heating` or `cooling` |

Where this leaves the app :

- **A setpoint on a program starts an override** :
  `setDerogatedTargetTemperature`, then `setDerogationOnOffState on`. The
  app asks for a duration first (1 to 24 hours) and sends
  `setDerogationTime` between the two. Home Assistant's setpoint has no
  duration to give, so none is sent and the device keeps the one it holds,
  which is what the official integration does. Unseen : what that duration
  is on a device nobody ever overrode.
- **A preset ends a running override first** (`setDerogationOnOffState
  off`), which the app's mode change does not : in Home Assistant the
  override is the preset shown, and choosing another has to leave it.
- **On alone.** The app never turns a zone on without a mode behind it.
  Home Assistant's heat does, so the zone comes back in the mode it had.
- **The app's "on" for a zone without a program** writes the mode `comfort`
  and no switch ; ours sends the switch too when the zone is off.
- **Stopping the heat pump leaves the hot water alone.** The app's stop
  also turns the tank off, and its other modes turn it on, where there is
  one. A mode select that switches the hot water is not what its name
  says ; the tank has its own switch.
- `drying` is declared and never offered by the app : it is listed only
  while it is the current mode. `manu` and `eco` are modes the app writes
  on other products ; they read as comfort and eco. `manu` is not offered ;
  `eco` now is, see *A zone can be left in eco* below.
- A zone whose `io:{Heating,Cooling}InternalSchedulingAvailabilityState`
  says `unavailable` is not offered prog. That state is #229's ; the app's
  own test for it was not traced.

**The override is a switch as well**, to end one from a card and to see
one the app started. Turned on, it is `setDerogationOnOffState on` alone,
the app's own short form : the override setpoint the zone already holds.

**The heat pump's mode is a select, and no longer a sensor** on a device
that declares the command : one entity per state. The tester's
`sensor.hp_actuator_*` for it goes unavailable on a test build.

**One execution, waited for, then the device is asked.** `POST exec/apply`
with one action per device answers an `execId` ; `GET exec/current/<id>`
answers the execution while it runs and nothing once it is over, polled
every 2 s for at most 60 polls, the app's own counts on the Magellan side.
Then, as the app does 1000 ms after a change, the zone is sent its refresh
commands -- mode and profile of the side, target temperature, remaining
override time, those it declares -- and the devices are read. The shapes
are `pyoverkiz`'s, read in its source and not installed.

**A failed execution is an error on the card.** An execution that is over
is gone from `exec/current` whether it worked or not, so once it is gone
`GET history/executions` is read for its id : `state` `FAILED` raises,
with the server's `failureType`. The official integration's tracker shows
why it matters -- a Somfy valve whose command ends `FAILED`,
`CMDDEPRECATED`, while the service call returns clean (core#197097) -- and
that the history does carry `COMPLETED` / `NO_FAILURE` (core#192903). A
history that does not answer, or does not hold the id, is not a failure.
The refresh that follows is not checked : it changes nothing. The event
listener would say the same sooner and is left out : registering one
shortens the session's lifetime, and nothing here fetches events.

**Two executions a change, not eight.** The official integration sends
each command and each refresh as its own execution, and a zone-control
setpoint change there is eight of them, enough for "Too many requests, try
again later" (core#190765, 2026-11). Ours is the change in one group and
its refreshes in another. No number for the limit is known.

**A refusal is told in the server's words, the known ones.** One
`errorCode` covers several refusals, told apart by the sentence beside it
(`pyoverkiz`'s table) : under `RESOURCE_ACCESS_DENIED`, "Not
authenticated" is a session that ended, and "Too many executions", "too
many concurrent requests" or "No such user account" are not. Only the
first is worth a login, so a 401 is answered with one only when its
sentence is that one or none we know. An error names the code and the
known sentence ; any other sentence is dropped, since nobody has read what
it may hold.

**The dump carries the last thirty changes**, `overkizWrites` : when, the
commands with their parameters under the device's stand-in address, and how
it ended -- `done`, `failed: <failureType>`, the refusal, or `still running`
past the wait. The first dump of the write build (2000.1.4b260, an Alfea
Extensa R32, one zone, no tank) listed every command the sequences use and
could not say whether one had been tried. Refreshes are not kept.

**A refused session is left alone for an hour, not for good.** It used to
stop the beat until the entry was reloaded. The official integration's
users show what that costs on this very server : it answers "invalid
authentication" to valid credentials and then stays unavailable for days,
the workaround being an automation that reloads the entry (core#189638,
core#192455). A login here is Atlantic's JWT handed over, not a password,
and one an hour is not what locks an account. The first read failing
still leaves the entry without an Overkiz side.

**Every setpoint is a number, and no longer a sensor**, on a device that
declares its command : a zone's comfort and eco setpoints for each side,
its override setpoint, the absence setpoints, the hot water's. One entity
per state, as for the mode. The app writes the two absence setpoints
together, heating first, whichever was moved ; so does the number, sending
the other at the value it reads. The bounds are ours -- 7 to 35 °C for a
zone, 5 to 35 for an absence, 30 to 65 for hot water -- since the devices
declare none and the app's were not read ; the device has the last word.

**The override's duration is kept in Home Assistant.** The app sends
`setDerogationTime` (whole hours, 1 to 24) with each override and nothing
reads one back : `io:DerogationRemainingTimeState` is what is left, in a
unit nobody has seen move. So the duration is a number that sends nothing
when it is set and is restored across restarts ; a setpoint on a program
then goes out as the app's three commands, the duration between the two.
Left unset, none is sent, as before.

**The hot water is a third tile**, #229's `io:AtlanticPassAPCDHWComponent`
(`uiClass` `WaterHeatingSystem`), reached through the heat pump like a
zone. Its label there is the server's own for a part nobody can name -- a
word, then the address and the part in brackets, the sensors' and the
meters' too, and the tank has no `core:NameState` -- so a tank under that
shape, or under none, is called hot water in the language of the install.
The dump masks the label : the shape is read, the word is not. The app's screen for a heat pump's tank is an on/off and a boost :
`setDHWOnOffState` and `setBoostOnOffState`, a switch each. On a boiler it
also chooses the mode -- `comfort`, `eco`, `internalScheduling` through
`setPassAPCDHWMode` -- so the mode is a select where the main component's
`io:PassAPCProductTypeState` is `boiler` and a sensor elsewhere. #252's
Naema is the first boiler's tank seen : its on/off and boost were written.

The hot water's comfort and eco setpoints are the one thing here the app
does not write for these products. The device declares the commands and
the official integration uses them, with whole degrees ; they are numbers
on that evidence.

**Cooling is offered where a zone is plumbed for it.** The app drops it
from the heat pump's modes when the installation is heating-only, which it
reads off the zones' `core:ThermalConfigurationState`. Ours : not offered
when every zone that says anything says `heating` ; offered when none says.

**An absence goes through the two services that already set one.**
`set_away_mode` and `clear_away_mode` take an entity ; one of this half's
names its appliance, whose main component gets `setAbsenceStartDateTime`
then `setAbsenceEndDateTime`, or `cancelAbsence`. A date is the object
`{year, month, day, hour, minute}`, month from 1, in local time : the app
builds it from the phone's calendar, ours from Home Assistant's time zone.
The app sends the dates only where `io:AbsenceSchedulingAvailabilityState`
is `available` and `io:AbsenceSchedulingModeState` is `dateScheduling`,
and the service refuses elsewhere. The object goes out as an object : the
app's library quotes a parameter only when its type is a string, and a
date is typed JSON. One thing unseen : what `core:AbsenceStartDateTimeState`
reads once set, #229's being empty. So no entity shows the absence yet ; a
zone in one reads `absence` as its profile.

**The weekly program is a calendar, written through `set_schedule`.**
The heat pump holds the programs, `core:TimeProgram<n>State`, a week of
three periods a day in the shape the Alfea's 101-104 mirror ; a zone names
the one it follows on each side, `core:Active{Heating,Cooling}TimeProgramState`,
and under `heatingAndCoolingCommonScheduling` the heating one serves both.
The first account read follows 1 heating and 3 cooling, of four held. A
zone gets a calendar per side whose internal scheduling is available,
read-only, a period being comfort and the rest eco, under the keys the
Magellan calendars already use.

`get_schedule` answers `periods` for any entity of a zone, and
`set_schedule` takes `periods` beside `slots` -- a start and an end, three
a day at most, an empty list for a day with none ; each half refuses the
other's shape by name. The write is the app's one command, on the main
component : `setTimeProgramById`, the number as a string and the whole week
as an array, every day present, unused periods `00:00`-`00:00`. The app's
library types them STRING and BLOB and quotes only the first (Android
3.35.0, 2026-12-10). So the days not named are sent back as read, and a
week that did not read whole is not rewritten. `refreshTimeProgramById`
follows where declared, with the same number ; the app never calls it, so
its parameter is a guess, and a refresh that fails is not held against the
change. The app never changes which program a zone follows, and neither do
we. Sent to no real device yet.

**The dump reads the setup in the session already open**, where the
account has a coordinator, and says how the beat goes (`poll` : whether the
last read worked, its error, the interval). It used to log in a second time
beside the running session and log out. The first tester's entities all
went unavailable at once on build 2000.1.3b260, where a refused session
stopped the beat for good ; whether the dump's own login is what ended the
session is not known, and one login fewer costs nothing.

It happened again on 2000.1.4b260 : values at 13:35:12, everything
unavailable at 13:45:12, ten minutes to the second after the entry loaded.
That build retries a refused session hourly, so a refusal would look just
like this ; the cause is still unread. The `poll` block is there to say it,
and the Home Assistant log carries the same sentence once.

**The devices are listed once a session, then followed by events.** Ten
reads of `setup/devices`, one a minute, is what both failures have in
common, and pyoverkiz marks `setup` and `setup/devices` as bulk loads the
server limits per session. So the list is read when a session opens, when
an event says the devices themselves changed (`DeviceCreated`, `Updated`,
`Removed`) and once a day ; in between, `POST events/{id}/fetch` every
30 s, the official integration's beat, after `POST events/register`. A
`DeviceStateChangedEvent` carries its values as text with a type (1 an
integer, 2 a float, 6 a boolean, 10 and 11 JSON, the rest text), cast
before it replaces the state held ; `DeviceAvailable`, `Unavailable` and
`Disabled` set the device's flag. A listener the server forgot ("No
registered event listener", "Invalid event listener id") is registered
again, once. After a change, two more fetches at 3 s and 10 s, so a
control does not wait for the beat. The dump's `poll` keeps the last
failures, dated (`failures`).

That the limit is what cut the tester off is a hypothesis : no log line and
no dump was taken while it was down. The event
feed is checked against the fake and by tests, on no hardware.

**The feed beats once a minute, as the Magellan poll does** (2026-12-10,
the maintainer's call). The README promises one poll per account, and the
two halves kept different beats : 60 s by an option on one side, a fixed
30 s on the other. The option went (*The poll interval is not an option*)
and both are 60 s. The tester's half hour without a drop (2000.1.5b260) was
at 30 s ; 60 s has run on no hardware. A listener nobody fetches from is
forgotten by the server, ten minutes on by pyoverkiz's reading of other
Overkiz servers, which a minute stays well inside.

**The override's time left and the absence's dates**, read in Android
3.35.0 on 2026-12-10. `io:DerogationRemainingTimeState` is minutes : the
zone's screen formats it as hours (the value over 60) and minutes (the
rest). `core:AbsenceStartDateTimeState` and `core:AbsenceEndDateTimeState`
are the object the commands take, `{day, month, year, hour, minute,
second}` on the heat pump's local clock ; a day or a month at 0 is no
date, a year at 0 is the current one, and the app calls the house away
while the end is still to come. So the zone gets a duration sensor and the
heat pump two timestamps, built where the device declares the state, since
the tester's dump declares both and holds no value for either. No real
value of any of the three has been read : the fake holds the dates the
commands write, and a dump taken during an absence would settle it.

**An absence switch and its two dates, as on the Magellan side**
(maintainer, 2026-12-10, after the tester asked how to set one). Where the
heat pump dates its absences and takes the three commands, the two
timestamps are date entities instead of sensors, and a switch sits beside
them. The switch is on while the end is ahead, the app's own test, so a
programmed absence reads on too. A date picked is kept in Home Assistant
until the switch sends it ; turning on without an end ahead is refused,
without a start it starts now ; a date changed while an absence is set is
sent at once ; turning off is `cancelAbsence`. What the dates read after a
cancelling on a real appliance is unseen : the fake empties them.

**What the first tester's hardware took** (Alfea Extensa R32, one zone,
build 2000.1.5b260, dump of 2026-12-10 with nineteen writes, every one
ending `done`). `done` is the execution completing on the server ; what
follows separates what the dump also shows from what it does not.

- Read back in the same dump : the comfort and eco setpoints (20.0 and
  19.0 after two changes each), the zone back on `internalScheduling`
  after `comfort`, the heat pump back on `heating` after `cooling`
  (`io:LastPassAPCOperatingModeState` reads `cooling`), the override off,
  and the weekly program : `setTimeProgramById("1", <week>)` with Thursday
  ending at 16:00, which `core:TimeProgram1State` then reads. So the
  number goes as a string and the week as an array, as the app sends them.
- Completed and not visible : the zone's `setHeatingOnOffState off` (it
  reads `on` again, by a route the dump does not show), and three absences
  each followed by `cancelAbsence`. After a cancelling the two date states
  are not listed at all, as before any absence ; what they read during one
  is still unseen, and the tester saw no effect in the app.
- The read held for thirty minutes of commands on the event feed. One
  fetch failed (`ServerDisconnectedError`, 13:35:34) and the next
  succeeded : the ten-minute cut of the two earlier builds did not recur.
- `core:HeatingPowerConsumptionState` and its `Extra` siblings read 6, 3,
  3, 0 as in the earlier dump, and the main component's attribute
  `core:ElectricPowerConsumptionStateMeasuredValueType` says
  `core:ElectricalPowerInkW` : rated powers in kW (the heat pump and its
  backup stages, most likely), not a sign that it runs.

**What the first boiler took** (#252's Naema 2 Duo 35, one zone with its
sensor, a tank, release 2026.12.4, 2026-12-10). The dump shows the tank's
`setDHWOnOffState on` and `setBoostOnOffState on` ending `done` and read
back in its states. The rest is the tester's account and screenshots, with
no dump of the state after : turning the zone off from the climate entity
also took the boiler's own mode from heating to stop, so the entity then
offered off alone, and choosing heating on the boiler's mode select brought
it back. The app sends nothing to the boiler on a zone's off
(`setHeatingOnOffState off` alone, Android 3.35.0), so the boiler does that
itself ; and in the app too a zone writes nothing while the boiler reads
`stop`. Its boiler class offers stop and heating, which the select already
comes to there, the zone declaring `heating` alone. Left as it is by the
maintainer's call : no departure from the app.

**Two folders, and the lint seals both.** The package is three layers
(issue #263, 2026-12-10). `magellan/` is the Cozytouch API : the account,
the hub, the tables, the model, and each platform's entities. `overkiz/`
is the other protocol. The root is what Home Assistant loads from there
(`__init__`, the config flow, the services, diagnostics, repairs, the
triggers, the voice tools) and one small file per platform that adds the
Magellan entities, then the Overkiz ones. A half imports its own folder and
nothing else of the package ; only the root names both.

Two ruff rules say it at the line. `TID252` with `ban-relative-imports =
"parents"` refuses `from ..`, which from either folder is the only relative
way to the root or to the other half. `TID251` bans the package's absolute
name inside `custom_components/`, the way around a relative import ; tests
and scripts are excused, that name being how they reach the package.
`tests/test_repo_rules.py` holds the same rule from the syntax tree.
`TID252`'s own message advises an absolute import, which the other rule
refuses ; the answer in a half is neither.

What moving cost : `services.py` held the program helpers the calendar
reads, now `magellan/program.py` ; `repairs.py` held the device issues the
hub raises, now `magellan/issues.py`. No logic changed and the snapshots
did not move. A logger set on `custom_components.cozytouch_cloud.hub` is now
`…cozytouch.magellan.hub` ; the package's own name still covers it. What
is left at the root with Magellan in it : `services.py` (the schedule and
absence actions resolve a hub), `llm.py`, `device_trigger.py`,
`config_flow.py` and `diagnostics.py`. They can come down one at a time.

**Three folders, and what seals them.** `magellan/` held what belongs to no
protocol : the domain and API address, the login and token, the poll and
its outage handling, consumption, the tariffs, the entry's runtime data. An
account driven over Overkiz alone uses all of it and no capability. It is
now `account/` (#274, redone on `main` with #309, maintainer, 2026-12-14),
and the rule is : a protocol imports its own folder and `account/`,
`account/` imports itself, the root names all three.

The account was cut in two. `account/account.py` keeps the session, the
token, the outage backoff, the setup view, zones, consumption, tariffs, the
absence and the Overkiz JWT. `magellan/client.py` is the device list, the
capability reads, the writes and their trail, the fault tables and the
catalogue, on the account's session. The account knows no client : it hands
each setup view to whoever asked through `on_setup_view`, and asks
`consumption_declared`, which answers None until the client replaces it. The
poll moved with it (`account/coordinator.py`), the status page and its
notice too (`account/outage.py`) ; the fault check it ran after publishing
is a callable the root passes in. The runtime data names the client
`magellan`. The setup's entities (consumption, tariffs) are added by the
root's platform files, after both protocols' ; a room's own consumption
stays a Magellan entity on the room's device, built on the account's sensor.

ruff has no rule for "the parent, but only this sibling", so `TID252` is
lifted for `magellan/` alone and `tests/test_repo_rules.py`'s `MAY_IMPORT`
is what holds the whole rule. `overkiz/` reached nothing of `account/` then
and kept `TID252` ; it lost it with #339, for the gateway link both halves
declare (`account/device_link.py`). The domain and the JWT are still passed
in.

No logic changed and the snapshots did not move ; nothing was run on
hardware. Loggers move with the modules (`…account.account`,
`…magellan.client`).

**A water heater on no heat pump.** A Sauter Pagosa, a thermodynamic water
heater, is on the Overkiz side alone : its account's setup view lists no
device, the same login answers 200, and the setup holds the heater
(`io:AtlanticDomesticHotWaterProductionV3IOComponent`, a
`WaterHeatingSystem`) and its energy meter. Nobody here owns one. All of
it is read off gduteil/cozytouch#210, which carries a fork tuned on one
heater (Daelle84/Pagosa) and a recording of its setup, now the `pagosa`
family ; Home Assistant's own overkiz integration drives the V2 of the
same component with the same commands. Before this the heater showed a
temperature called "outside", a setpoint and its energy, and nothing to
change.

It is told by `io:DHWModeState` on a hot water device, never by its name,
so another heater of that shape gets the same entities. What it gets :

- its mode, `setDHWMode` among `autoMode`, `manualEcoInactive` and
  `manualEcoActive` ;
- its one setpoint, `setTargetTemperature`, whole degrees, 50 to 62 and
  55 at most in eco, refused here in the automatic mode : the fork's
  bounds, measured on that heater, and the official integration's 50-62 ;
- its boost : `setBoostModeDuration` then `setCurrentOperatingMode` with
  `relaunch: on`, ended by the flag alone. The command carries both flags
  of `core:OperatingModeState`, so the absence goes out as it stands. The
  days (1 to 7) are kept in Home Assistant, as the override's hours are :
  the heater reads 0 with no boost running, and 0 is refused ;
- sensors : the water, the days of boost left, the absence's duration,
  the two time slots on one line, the heating hours, the capacity, and
  the two running times, off by default and without a unit (the official
  integration says seconds, which 8362 for a heat pump's whole life is
  not) ;
- a water heater entity over the same writes.

After every change the heater is asked to read its mode, its setpoint,
its boost and its flags again, where it declares the refresh ; the fork
asks for one or two of them by change. An absence is the flag unless
`io:AwayModeDurationState` reads `0` : the flag stayed on for hours after
one ended there. During one, nothing is written but the end of a boost.

A Thermor Aéromax VMC 4 (#333, 2026-12-22, the V2 component,
`io:AtlanticDomesticHotWaterProductionV2_AEX_IOComponent`, beside an Alfea
Excellia AI on the same account) is told the same way and gets the same
entities ; its owner changed the mode from Home Assistant and the dump's
`overkizWrites` reads `done`. It reports one more temperature,
`io:MiddleWaterTemperatureState`, which the Pagosa does not : a sensor of
its own, "Middle water temperature", the official integration's name. On
that one dump it reads 53 while `core:TemperatureState` and the setpoint
both read 50 ; the Pagosa's `core:TemperatureState` reads 52 for a setpoint
of 50, so it is no copy of the setpoint there. Which of the two is the
water somebody draws is not known from one reading : the water heater
entity keeps `core:TemperatureState` as its current temperature, where the
official integration shows the middle one. The `aeromax` family is its
fixture. Two of its powers are sensors too, `io:PowerHeatPumpState` and
`io:PowerHeatElectricalState`, the heat pump's and the electric backup's,
in watts : the unit is the official integration's word alone, and both
read 0 in the dump, the heater idle, so no running value has been seen
here. `io:PowerConsumptionFanState` reads 18 there and is not shown : the
official integration does not show it and nothing says what 18 counts.
The vendor's app does not settle it : Android 3.35.0 names none of the
four states (the middle temperature, the three powers), in its code or its
Flutter half, while it does name `io:DHWModeState` (read 2026-12-23). So
the app shows none of them, and the heater being a VMC model, whose fan
also extracts the house's air and never stops, is the only hint that 18 is
watts.

Left out, each for want of a heater to try it on : starting an absence
(the fork writes the setup's period and two commands, one of them refused
even from the app), writing the time slots (both in one command, the
heater renumbering them) and the heating hours. That fork also met a 429
on the full setup read every 240 s, a day long ; the setup is read once a
session and daily here, and a 429 is still not told apart from any other
refusal. Sent to the fake cloud only (2026-12-14) : nothing here has
reached a heater.

### A towel dryer on central heating

A Thermor Riviera 2 "mixte" (#353, 2027-01-02 ; `RIVIERA 2 M`, the
`AtlanticElectricalTowelDryer_IC3` component, beside #252's Naema on the same
account) is heated by the boiler's water or by its own electric element.
It had sensors and no climate entity. It is told by the command only a
towel dryer takes, `setTowelDryerOperatingMode`.

**`core:WinterModeState` on is read as "the boiler heats it".** Its manual
says the control box then regulates nothing and only the boost key works ;
the app shows no setpoint, no temperature, and the boost switch ; the dump
taken beside that screen reads winter mode `on`, `io:WinterModeSupportedState`
true. `core:OperatingModeState` does not say it : it reads `external`,
manual, as on two Sauter Asama with no water circuit in the public fixtures
of Home Assistant and `pyoverkiz`, and those report no winter mode at all.
Atlantic's app decides the same way (Android 3.35.0, read 2027-01-02) : both
states together are its winter mode, where it shows no temperature, keeps
the boost, and refuses a program or an absence. The dryer was seen in that
position only : a dump with it back on its element should read `off`.

So in winter mode the climate entity shows neither temperature and offers
the boost alone. Its mode is its own element's : heat while boosted, off
otherwise, the element being unpowered. The room sensor stays, 20.25 there.

On its own element it is written as that app writes it : `external` is
heat, `internal` (its program) is auto, `standby` is off ; boost and drying
are `setTowelDryerTemporaryState`, ended by `permanentHeating`. `auto`, the
app's fourth mode, is read as auto and never sent. The app follows a boost
with the minutes chosen ; none are sent here, so the dryer holds its own (60
and 120 there).

The setpoint is `setTargetTemperature`, but while the program holds `eco`
(`io:TargetHeatingLevelState`) : there it is an override,
`setDerogatedTargetTemperature`, and 0 to end it when the eco setpoint is
asked for. That one is the setpoint less
`io:SetpointLoweringTemperatureInProgModeState`, held within 10 and 19, and
is what the card shows then. From a setpoint of 7, frost protection,
`cancelHeatingLevel` goes first ; the app also splits that write in two on
the eco side of a program, which is left out. The top is
`core:MaximumTargetTemperatureState`, 28 where it is not declared, as here.

`core:BoostModeDurationState` is the minutes left : 38, then 36 in a later
dump, with the app at 43 a few minutes before. On a water heater the same
state is days.

Part 7 is the room, the official integration's index. Part 5 reads 0 here
and on an Asama Connect, and both were called "outside" : part 7 is named
after the room and part 5 makes no sensor any more.

Sent to the fake cloud only : nothing here has reached a towel dryer.

**A zone control is driven apart, as the app does**, and none has been
seen : no dump, the fake holds none. It is told by `ZoneControl` in the
main component's controllable name or widget, the app's own test. Read in
Android 3.35.0, 2026-12-10 :

- its mode is preceded by `setHeatingCoolingAutoSwitch`, `on` for auto and
  `off` for anything else ; auto sends no mode, only `refreshOperatingMode`.
  The select offers drying and auto there alone, and reads auto while
  `core:HeatingCoolingAutoSwitchState` is `on` and the mode is not `stop` ;
- afterwards the main component is asked `refreshZonesPassAPC{Heating,Cooling}Profile`
  and `refreshZonesTargetTemperature`, thirty seconds later and not one ;
- a zone is put on `manu` where a heat pump's is put on `comfort` -- the
  preset is `manual` -- and a manual setpoint is `set{Heating,Cooling}TargetTemperature`,
  also a number each ; it has no program while drying, and follows the
  heating program on both sides.

Its main component's widget holds the word `Zone`, so a zone is now a
`HeatingSystem` with the word that is not part 1.

**Which program a zone follows is not offered.** The zone declares
`setActive{Heating,Cooling}TimeProgram` ; the app never sends them, so the
parameter -- the number as the state reads it, a string -- is a guess. A
select per side, off by default, sent it until 2027.1.6. The review on
hacs/default#17833 refused that : off by default still writes a guess to a
heat pump. It is gone, and the 2.6 migration drops its registry entries ; a
capture of the command carried out on hardware is what would bring it back.

**Nothing else dates an absence.** The app's heat pump has the two dates
and `cancelAbsence` and no `setAbsenceMode` ; under a scheduling mode
other than `dateScheduling` it sends nothing, and so do we.

**A sensor a number replaced is removed.** A setpoint was a sensor in the
read-only builds ; the tester's zone kept five of them, unavailable, beside
the numbers. At setup a registered sensor whose state is now a control on
a listed device goes ; one whose device is missing from a read stays.

**No state says the heat pump is running.** Asked by the first tester. The
Alfea's dump holds the mode, the zone's profile and cumulative energy
meters, no compressor or demand state ; `core:HeatingPowerConsumptionState`
and its `Extra` siblings read small integers of unknown meaning. Two dumps,
one running and one idle, are what would say.

**The first write on hardware** : the tester moved a setpoint on build
2000.1.4b260 and it took (Alfea Extensa R32, one zone, 2026-12-10), by
their word and before the dump kept writes. Nothing else is confirmed.

### A zone can be left in eco (issue #337)

An Alfea Excellia AI 14's owner (one zone, a heating and cooling zone
component, 2026.12.9) asked for eco : the official integration, on the same zone,
offers it as a preset and ours offered the program and comfort alone, the
two the app writes. Outside a program the zone could be held at its
comfort setpoint and never at its eco one, which the device holds, which
is a number here already, and which nothing else reaches.

So eco is a preset beside comfort, `setPassAPC{Heating,Cooling}Mode eco`
after the same switch, and a setpoint moved in that mode goes to
`setEco{Heating,Cooling}TargetTemperature` as it already did when the
mode was read. Not on a zone control's zone, which the app holds in `manu`
and which nobody has seen.

This is the one zone mode offered that the app does not write on a heat
pump. What stands for it : the device's own mode list, the official
integration writing that value for years, and an owner asking. What does
not : it was sent from here to no device. The issue's screenshots are of
the two integrations, not of the app, so the app was read again (Android
3.35.0, its PassAPC zone class, 2026-12-23) : the modes it lists for a
zone are off, the program and on, manual on a zone control, and nothing
else. Eco there is a setpoint and a profile of the program, never a mode
to choose.

The owner's own app says the same (three screens, 2026-12-23, on the
issue) : the zone's screen has two buttons, stop and the program, and a
temperatures screen with comfort, eco and the absence's heating setpoint
as three sliders ; the heat pump's has stop and heating. No button for
comfort either on that zone, which is on its program : the app's "on" is
read in its code, not seen there.

The rest of the official integration's list is not taken. Its `auto` and
`home` are the program, `prog` here ; `away` is the absence, which has its
services, switch and dates on the heat pump ; `frost_protection` is the
mode `stop`, the zone turned off ; `external` is `externalScheduling`, for
a wired thermostat nobody reported.

**The radio signal is a sensor.** Set beside the official integration's
entities for the same account, ours lacked one more thing : the signal
level, `core:RSSILevelState`, on the heat pump and on the water heater
(100 and 76 in this dump, beside `core:DiscreteRSSILevelState` `good` and
`normal`). A diagnostic sensor, off by default as theirs is, in % where
theirs says dB : the value runs to 100. Everything else they show for this
account is already here under another shape.

The same dump is the second device a zone's writes were read back on :
sixteen of them, on/off, an override and its end, program and comfort,
every one `done`.


## `custom_components/cozytouch_cloud/device_trigger.py`

### Two gaps, and nothing else

Home Assistant already builds device triggers out of the entity domains a device
happens to have : the connectivity binary sensor gives "connected" and
"disconnected", the away-mode switch gives "turned on", the climate entity gives
"HVAC mode changed". Nothing there reaches the weekly program, and the program is
what these devices are scheduled by — it keeps running when Home Assistant is
off, which is the whole reason the two schedule services exist.

So this module fills two gaps and no others :

- the program is seven diagnostic sensors, one per day, that no entity groups,
  so "the heating program changed" has no entity to be triggered on ;
- `climate.device_trigger` offers `hvac_mode_changed` and the two current-value
  triggers and no preset trigger at all — and the preset is where prog, override
  and basic are reported.

There is deliberately no `device_condition.py` and no `device_action.py`. The
`climate` domain already ships both for presets : "Cozytouch is set to prog" is
a condition Home Assistant writes itself, and setting one is a climate device
action. Adding ours would put two entries with the same meaning in one picker.

Both kinds are offered only when the device reports what they read : a water
heater with no cooling program gets no cooling trigger, and a device whose
climate entity has no prog preset gets none of the three. Which presets exist is
on the entity and not in the registry, so a climate entity with no state yet
answers for none of them — the same read `climate.device_trigger` makes.

The trigger list follows the programs the schedule services know : a program
nothing can read back is not one an automation should be told changed.

### Both halves fail silently, which is why they are tested

A trigger that never fires logs nothing. `tests/test_device_trigger.py` pins
which triggers a device is offered and what each one then watches.

- A schedule trigger carries no `entity_id` : a program is seven sensors, and
  which seven is a question about the device rather than about any one of them.
  It resolves to registry ids rather than entity ids, so an entity that gets
  renamed keeps working.
- A day sensor that is merely unreachable has not been reprogrammed, so the trip
  through unavailable and back is ruled out at both ends. Ruling both ends out
  also turns it into a state-value trigger : with no `to` or `from` at all, the
  state trigger fires on attribute changes too, and a renamed entity would read
  as an edited program.
- A preset trigger watches the `preset_mode` attribute and not the state : the
  state of a climate entity is its HVAC mode, and a setpoint change would fire
  it.
- `for` is offered on the preset triggers only. "Overridden for two hours" is a
  thing to automate on ; "changed for two hours" is not, since a program that
  changed does not change back.

### A sensor's capability id is the tail of its unique id

Sensors are keyed `cozytouch_{subentry_id}_{capabilityId}`, and a subentry id
carries no underscore. The two away-mode timestamps are the exception,
`{subentry_id}_0` and `{subentry_id}_1`, and 0 and 1 fall outside every program
block, so they rule themselves out.

## `custom_components/cozytouch_cloud/magellan/datetime.py`

### A room reads the absence window, it does not set it

The 2026-08-28 setup view of a Navizone has the away window on the gateway as
capability 222 — `[1786658400,1787954400]` — and the same pair, to the second,
on the room slot as 100260. 100260 had no row at all, so it fell through as an
unnamed id and only appeared with "create entities for unknown capabilities"
switched on. It is mapped now, with the same `AWAY_MODE_TIMESTAMPS` reading as
222 and 226.

A Kelud (1381, 1382, 1385) and a Thermor Riva 5 (1560) report both 222
and 100260, each the same pair, beside the switch 152. Both built the start
and end entities under the same two unique ids -- `{subentry}_0` and
`{subentry}_1`, which carry no capability id -- so Home Assistant logged
four errors at every start and dropped one pair. 100260 names 222 as its
duplicate the way 226 does : a device reporting 222 keeps 222's pair, and a
room behind a gateway, which reports 100260 alone, keeps its own.

The row was first written on gduteil/cozytouch (fc73518, 2026-10-07, from
two Kelud captures, 1381 and 1382) and did not come across with the rest of
that commit in #202 ; a Kelud Etroit 500 W (1385) logged the four errors
again on 2026.12.4. The Riva 5 is the family fixture from #233.

222 and 226 name each other, so the hub keeps whichever the payload lists
first. 100260 yields one way, and 222 cannot name it back : a capability
has one duplicate, and 222's is 226. `without_one_way_duplicates` therefore
drops 100260 wherever it sits, rather than only when 222 came before it.
Every capture in `scripts/test_ha/families/` lists its ids in ascending
order, so 222 does come first there ; nothing in the API promises it.

What the room does not report is a switch: neither 152 nor 227, only 100261,
which reads whether the absence is on and is a binary sensor. That matters
because a datetime entity sends nothing while the absence is off — it keeps
the date on the hub, and the write happens in `set_away_mode`, which the
away-mode *switch* calls when it is turned on. A room would therefore have got
two date pickers that accept a date,
show it, and send nothing: a control that fails silently, which is worse than
no control.

So the datetime platform builds the pair only for a device that also reports
one of the ids the table types as `AWAY_MODE_SWITCH`. The set is derived from
the table rather than listed, so an away-mode switch mapped later brings its
pickers with it and a device that reports timestamps alone keeps reading them
as two sensors.

The timezone id stays 315 on the room's row although no room reports it:
`get_capability_value` answers "0" for an id a device does not carry, which is
the offset a missing timezone should mean.

## `custom_components/cozytouch_cloud/config_flow.py`

### One entry per account, one subentry per device

The account is what the credentials buy — one login, one setup view — and the
devices are what somebody actually wants entities for, added at setup time or
later from the integration page.

That shape is also why reauth is one dialog and one write, with no loop over
sibling entries : the credentials exist in exactly one place, and reloading that
entry brings every device on the account back with it. Before the reauth path
existed, a changed Cozytouch password left the account retrying the old one for
as long as the installation ran, saying only that it could not connect. The
username is not asked for again — changing it would point the entry at a
different account, which is an entry to add and not a password to fix.

`validate_input` raises `InvalidAuth` for a refused password and `CannotConnect`
for an account that could not be asked, and the caller shows a different message
for each : "check your password" is unhelpful advice during an outage.

The device list is read once on the way into the subentry step and kept across
the submit : the step is re-entered to answer the form, and logging in again to
resolve the id somebody just picked would double the cost of adding a device for
nothing.

### Only the device id travels in a picker option

It used to be a whole dict — credentials included — serialised with `str()` and
read back with `ast.literal_eval`, which put the account password in the form
the browser posts.

### Both options are account-wide

`dump_json` always was, since there is one `Cozytouch.json`. `create_unknown`
follows it rather than earning a reconfigure flow per device for a setting used
to work out what a value means.

### The poll interval is not an option

It was one, 15 s to 10 minutes, 60 by default, until 2026-12-10. It bought
little : one request refreshes the whole account, a minute is far inside
the `rateLimit` of the one account captured, a control is read again right
after a write, and no amount of asking makes a radiator report sooner. It
cost a setting to explain, bounds to hold it between, and a second set of
bounds once the Overkiz feed had to follow it, since ten minutes is where
that server forgets a listener. So the maintainer dropped it : both halves
ask once a minute. A `poll_interval` left in an entry's options is ignored,
and whoever had set another value is back at a minute ; nobody is known to
have. The `rateLimit` ceiling stays, and still never bites.

## `custom_components/cozytouch_cloud/translations/`

### Five languages, and why these five

The catalogue says where the hardware goes. Water heater ids carry the badge in
the name — `AE` is Austria Email, `THE` and `TH` Thermor, `SA` Sauter, `ATS`,
`NEU` — and one boiler id reads `Naema Micro 25 Cuerpo Caldera`, in Spanish. A
model sold into Austria rather than Germany is its own id (2375/2376). So
Spanish, German and Italian were added next to English and French. Those are
commercial names, though : they come from the catalogue and stay verbatim in
every language, so none of this reaches `strings.json`.

The three files were generated by substituting values into `en.json`, which is
why the key order and the column alignment match it line for line. The
generation refused to write a file with an English value left in it, so the
parity the tests check was true before they ran.

What they are not is the wording of the Cozytouch app in those languages : the
glossary below is general HVAC vocabulary, picked once and applied throughout.
A native speaker who owns the hardware will have corrections, and that is the
expected way these improve.

| English | es | de | it |
| ------- | -- | -- | -- |
| DHW | ACS | Warmwasser | ACS |
| Override | Anulación | Übersteuerung | Forzatura |
| Air circulation | Circulación de aire | Luftumwälzung | Circolazione dell'aria |
| Tank | depósito | Speicher | serbatoio |
| Resistance | Resistencia | Heizstab | Resistenza |

Boost, Prog, Powerful, Eco+ and V40 are product terms and stay as they are.
`[%key:common::…%]` references are left alone : Home Assistant resolves them per
language, and rewriting one would replace a translated string with ours.

### The tests glob the directory

`strings.json` heads the list as the reference the others are compared against;
the rest is `translations/*.json`. Four test files carried the same hard-coded
triple, so a sixth language would have been complete in the UI and unchecked in
CI — which reads exactly like passing. The glob means a contributed file is
held to the same completeness on arrival, and every capability added afterwards
has to fill it.

### The air circulation is a fan, declared on its own row

Air circulation is one thing the hardware does -- blow air, at a speed -- and
was three entities: a switch on 102024, a speed select on 102004, a duration
on 102021. None of Home Assistant's fan vocabulary reached it: not the card,
not the voice assistants, not the `fan.*` services.

It is a fan now, and the ids live on the row rather than in the platform:

    102024: Entity(
        name="air_circulation",
        type=CapabilityType.FAN,
        extra={"speedCapabilityId": 102004,
               "modelList": "AirCirculationSpeeds"},
    ),

`fan.py` knows no capability id at all, so a second device whose fan is some
other pair of ids costs a row and no code. A Home Assistant fan has no notion
of a duration, so 102021 stays the `DURATION_SELECT` it was, beside the fan
rather than inside it ; its ids joined the row later, for the start alone
(*A start writes its duration first, as the app's launch does*).

The speeds come from the model (`AirCirculationSpeeds`), which is what turns
the API's `1`, `2`, `3` into the 0-100 Home Assistant speaks -- 33, 66, 100.
A model naming no speeds still gets a fan; it runs or does not, rather than
being given an invented scale.

Two readings are chosen rather than inherited. A fan that is off reads 0%,
not its last speed, so a card's slider agrees with the state beside it. And a
speed asked of a stopped fan starts it, in that order, rather than storing a
setting that visibly does nothing.

Migration 2.4 is what stops the three lines being four. The switch is
**removed** from the registry -- the switch platform no longer claims 102024,
so the entry would sit unavailable forever, which is the same reasoning as 2.3
and capability 312. The select is **disabled** instead, once and not per
start, because that entity still exists and somebody who wants the dropdown
back can have it. A removed entity cannot be re-enabled; a disabled one can.

What this costs: an automation pointing at the old switch stops working, and
says nothing when it does. That is the same trade 2.2 made for the per-day
program sensors, and the reason the entity is removed rather than left to rot
is that an unavailable entity is a worse silence than a missing one.

### A start writes its duration first, as the app's launch does

Seen on the maintainer's Navizone, 2026-12-14 : the duration select had read
unknown for days (102021 off the grid), the fan was turned on from Home
Assistant, and the three rooms ran air circulation with 00:00 on their timer.
Choosing 03:00 afterwards wrote 102021 = 180 and the countdown (102023) started
from it.

The Android app cannot get there. Its `LaunchAirMixingUseCase` takes a speed
and minutes, and writes the duration (`AIR_MIXING_DURATION`, 102021) before
anything else. Its default, `IAirMixingFeature.getDefaultDuration`, is twice
the step (102022) kept between the minimum (102025) and the maximum (102026)
-- 30 minutes on the 15-300 grid every room reporting 102021 declares ; the
app's fallbacks are 15 for the step and the minimum, 14400 for the maximum.

So a start -- `turn_on`, or a speed asked of a stopped fan -- writes 102021
first : the device's own duration when it holds one, the app's default when
it holds 0, nothing or something that is not a number. The ids are on the row,
so `fan.py` still names none. A device that does not report 102021 starts as
it did, and a speed changed on a running fan writes no duration.

### Where the app shows air circulation

Read from the same decompiled app : `GacomaTransverseRoom.getComposableSteeringScreens`
adds the air circulation screen only when the room's thermal ambiance scope
(358) reads true and its *available* air-mixing modes (102006) carry the fan
bit, 128. Where 358 is false, it shows a fan screen instead when the
available services carry `Service.FAN`, 128 too. The older fragment path
(`getDevicesInRoom`, deprecated) asked only whether the *supported* modes
(102005) carry the fan.

The maintainer's rooms read 358 = 1, 102005 = 413 (fan supported) and
102006 = 285 (no fan), 102006 unchanged since August. So the current app
shows them no air circulation, which is what the maintainer saw on
2026-12-14, and nothing Home Assistant wrote caused it. Home Assistant keeps
the fan : the room accepts the writes and runs it. When the app last showed
it, and in which version, is not known.

## `custom_components/cozytouch_cloud/llm.py`

A weekly program is the thing in this integration a person is most likely to
want to say out loud -- "hold 21 in the morning", "stop heating the bedroom
after ten" -- and the least likely to want to click through seven days for.
Home Assistant's `llm` integration platform is what makes that possible
without anything registering anything : the `llm` component imports
`<integration>/llm.py` from every loaded integration and asks it for tools.

The two tools are deliberately **not** the two services.

`set_schedule` writes a whole day, because a whole day is what the device
stores : ten slots, the first at 00:00, and writing one replaces the lot.
Handing that to a language model means asking it to copy the eight slots it
was not asked about back out, unchanged, every time. It will usually manage.
The time it does not, the day that gets written is the day it remembered, and
nothing in Home Assistant can tell that apart from a day somebody meant. That
is a heating program silently losing its evening, found a week later.

So the writing tool is a *period* -- entity, program, days, start, end,
temperature -- and the merge happens in `apply_period`, in Python. The model
says what to change; what not to change is not its problem. The reading tool
stays raw, since reading cannot lose anything.

`apply_period` is in `services.py` rather than here for two reasons : it is
the same operation `calendar.async_create_event` already performs when an
event is drawn over a day, and it has to stay testable on an install too old
for the `llm` platform. It is not yet wired into the calendar -- that path
has its own pinned behaviour around overlapping events, and changing it is a
separate change with its own evidence.

Three rules it enforces that the raw service cannot :

- the slots the period covers are *replaced*, not kept, or a slot inside the
  period would take charge in the middle of it
- the slot closing the period carries what was in charge there before, which
  is what makes "21 until 17:00" leave 17:00 onwards alone
- a slot asking for what is already running is dropped, because a day holds
  ten and one that changes nothing is one fewer for a period that would

Midnight as an end means the end of the day. A person saying "22:00 to
midnight" is describing the last stretch of the day, and the last slot of a
day already runs to its end, so there is nothing to put back after it.

Days that come out identical are written in one call : the service refreshes
the device once per call, and "every day" would otherwise be seven refreshes
for one sentence.

Exercised on 2026-09-17 against a real conversation agent (OpenRouter, Home
Assistant 2026.9.2) : reading a program back and writing a period both work,
on heating and on cooling. The first call there is what produced the device
list in the prompt -- the model asked for `climate.clim_chambre_parents`, the
entity being `climate.chambre_parents_clim_chambre_parents_climatisation`.

The platform is newer than the Home Assistant version `hacs.json` declares.
Nothing guards the import, and nothing needs to : an install without the
`llm` component never imports this module. What does need saying is that
`tests/test_floor.py` imports every module, so `llm` is named as absent from
its list, and `tests/test_llm_tools.py` skips itself where the platform is
missing.


### The absence tools hand the model's dates to the services as they are

The program tools do their own merging because a day on the device has to
be rewritten whole. An absence has nothing to merge into : it is a window and
a switch, and `set_away_mode` already writes both, on every account, as
programmed when the start is still to come. So the tools take a start and an
end as the model says them, in the home's local time, and call the service ;
what they answer with is read back from the devices, off, programmed or on,
so the assistant reports what was set rather than what it asked for.

They are offered where an away switch is exposed to Assist, found by its
translation key, and not otherwise : a room reports the absence but has
nothing to set it with, and a switch kept from Assist is not a tool either.

### The tools carry the domain, twice : in their name and as their integration

Home Assistant 2026.11 asks three things of a tool an integration provides,
and logged all three on a live 2026.11.1 install (2026-11-10) :

- its name starts with the domain and two underscores, `cozytouch__…` ;
  unprefixed names stop being accepted in 2027.3, the first of the three
- it says which integration provides it, `integration = "cozytouch"`, from
  2027.10
- it answers with a `ToolResult` rather than a bare object, from 2027.11

The names were `cozytouch_get_schedule` and the like, so the rename is the
one visible change : a conversation agent, or an MCP client reaching Assist,
sees `cozytouch__get_schedule`. It was agreed with the maintainer before
being made. Nothing in the prompts names a tool, so they did not move.

`integration` is a class attribute on a base the five tools share, which an
older `Tool` simply ignores. `ToolResult` does not exist on 2026.8.3, so
`_TOOL_RESULT` reads it off the module and `_result` answers with the bare
object where it is absent -- the shape those releases expect. That branch
goes when the floor passes the release that added it. `_read` stays a plain
dictionary : the period tool reads the day through it before writing, and
only what a tool hands back to the agent is wrapped.

`tests/test_llm_tools.py` checks the name and the integration the way
`homeassistant.components.llm` does, and unwraps every answer, asserting it
is a `ToolResult` wherever the release has one.

### An Overkiz tank is a water heater too

Its switches, its mode and its two setpoints were all it had, where a
Magellan tank gets the card Home Assistant draws for one.
`overkiz/water_heater.py` adds that entity beside them and removes nothing. Its
operations are what the other entities already write : off
(`setDHWOnOffState`), the boost (`setBoostOnOffState`), and between them
the modes of the tank's select where it has one -- a boiler's -- or plain
on. Off is read first and the boost before the mode. Choosing an operation
turns the tank on where it is off and the boost off where it is on, in one
execution, then writes the mode ; that order is ours, the app was not read
for it. A temperature goes to the setpoint the tank is heating to : eco in
eco mode or on a program whose profile says eco, comfort otherwise, a whole
number between the numbers' own bounds. It shows no current temperature :
no state seen carries one.

Checked in the test HA against the fake. No tank has been seen on
hardware, on a heat pump or a boiler.

### The voice tools reach the Overkiz half

They were written before it existed, and found it by accident : a zone's
climate is a climate of this integration, so it was listed as holding a
program, and the period tool then asked `get_schedule` for `days` where a
zone answers `periods`. The absence tools looked for the `away_mode`
switch alone, so an account with only a heat pump had no absence by voice.

A zone holds comfort periods, three a day at most and no temperature, so
"hold 21 °C from 8 to 10" has nothing to write to. It gets a tool of its
own, `set_schedule_comfort_periods`, that takes the day's periods and hands
them to `set_schedule` : three pairs of times is small enough for a model
to copy, which nine slots were not. It replaces the days named rather than
merge into them ; the prompt says to give every period the day keeps. Each
of the two writing tools refuses the other kind of device by naming the
tool that takes it, and the prompt lists the two kinds apart. A Magellan
device whose week is a read-only mirror (the Alfea's, 101-104) is told so
instead of raising a `KeyError`.

The absence tools take the heat pump's `overkiz_absence` switch beside the
Magellan one ; the services already sent an Overkiz entity's absence to
its appliance. Reading one answers from the two date states : off unless
the end is ahead, programmed while the start is too.

Tested against the tests' zone and heat pump, on no hardware and through
no real assistant. The one account read so far was dumped after its
absences were cancelled, with the date states gone (*A zone and the heat
pump are written as the app writes them*) ; whether they show during one,
which is what this reading rests on, is unseen.

## `custom_components/cozytouch_cloud/www/cozytouch-schedule-card.js`

The calendar came first and is the wrong shape for this. Home Assistant's
calendar card draws a week as a diary : one column per day, events as boxes,
and the setpoint typed into an event's *title* because a calendar event has
nowhere else to put a number. It works, and every one of those is a
concession. Nothing stops a title being "lunch", and nothing shows Tuesday and
Wednesday differ at a glance.

A 7×24 grid came second, and was built as far as painting a span with the
pointer. It reads beautifully and it edits badly, for one reason that never
went away : a cell is an hour and a device stores slots, so every gesture had
to be translated. Painting one hour meant writing that hour *and* a second
slot to close it, a day holds ten of them, and the ceiling arrived without
warning in the middle of an edit. What the grid was good at -- seeing the
shape of a week -- is not what somebody opens the card to do.

So the card is the list the device actually holds. A day is its slots, each
one a chip carrying the two things a slot is : when it starts and what it asks
for. Ten chips is the ceiling, and ten chips is what you see. The grid is in
the history if it is ever wanted back.

Closed, the card is one line : what the program is asking for at this minute,
on today's day. That is what a dashboard is read for -- the week is what it is
opened for, so it sits behind a click. The reading is `inChargeAt` on today's
slots, which is already what the calendar and the editor agree on, and the
clock comes from the browser rather than from a timer : nothing is focused
while the card is closed, so redrawing on a Home Assistant state update keeps
the head current without the card owning an interval. A card left open on a
dirty day stays open whatever the caret says, since a hidden Save is a lost
edit.

### Its fields are sized to what they hold (issue #210)

The time and setpoint fields had fixed widths, 44 and 24 px, measured on a
desktop browser. Android's time field keeps padding of its own, and #210's
screenshot showed `05` for `05:00` and `20,5` run into its degree sign. The
fields now size to their content where `field-sizing` exists, and fall back
to widths in `em` that hold `00:00` and `20,5` where it does not. The default
title also comes from the card's own strings (`Programme chauffage`), where it
was the program's English key with `text-transform: capitalize`.

### Why it ships inside the integration

`nielsfaber/scheduler-card` is the obvious alternative and cannot do this. It
schedules from Home Assistant : it calls `climate.set_temperature` when a
cron-ish trigger fires, so the program lives in Home Assistant's database and
stops when Home Assistant stops. This card writes capabilities 196-202 or
203-209 through `cozytouch_cloud.set_schedule`, which is the program the device runs
on its own. The distinction is not academic -- a house heats correctly through
a Home Assistant upgrade only in the second case.

That is also why the card is a file in `www/` served by the integration,
rather than a separate HACS frontend plugin. The card and the service it
writes through are one thing; shipping them apart means a version pair that
can be wrong, and a second HACS repo to keep for one file. The static path is
registered once per Home Assistant, not per config entry.

### Served, not loaded

`add_extra_js_url` would load it automatically, and is the sanctioned way to
do that -- its docstring in `frontend/__init__.py` says in as many words that
it exists for custom integrations, and no core integration calls it. It is
still not used here. It loads the file on *every* frontend page for *every*
user of the installation, and this card is for the households that edit a
program, which is not all of them. 11 KB is nothing; a script in everyone's
page that most of them will never render is not nothing.

So the integration serves the URL and stops there. Somebody who wants the
card adds `/cozytouch/cozytouch-schedule-card.js` as a dashboard resource,
once. That is one manual step at install against no cost for anyone who skips
it, and it is the step every HACS frontend plugin asks for anyway.

The card is served by a `HomeAssistantView`, not by a static path, for one
header. `async_register_static_paths(cache_headers=False)` sends *no*
`Cache-Control` at all -- `_serve_file` in `http/server.py` returns a bare
`FileResponse` -- and a browser given no instruction caches on its own
heuristic. The symptom was a card that had been replaced on disk still drawing
the old grid after a hard reload, which reads exactly like a failed copy. The
view answers with `Cache-Control: no-cache`, so the browser revalidates and
gets a 304 for the usual case.

The alternative was a `?v=` carrying the manifest version, which works only
while the integration writes the url itself -- here the user typed it, and an
update must not need them to retype it.

### The rules the list enforces

`checked` refuses what `build_matrix` refuses, on the spot rather than at
Save : two slots at the same time, and a day that no longer begins at 00:00.
The reason to duplicate the check rather than let the service answer is that
Save writes a day at a time, so a refusal on Thursday arrives with Monday to
Wednesday already written.

The 00:00 chip has no remove button at all, rather than a button that always
refuses. Its setpoint is editable like any other, which is what somebody
reaching for its remove button actually wanted.

A day holds ten slots, mirroring `MAX_SLOTS` in `services.py`, and the `+`
disables itself on the tenth with the reason in its tooltip. It does **not**
read capability 306 : the frontend has no hub, and 306 only ever tightens the
ceiling, so the worst case is the service refusing what the card allowed.

`addSlot` puts a new slot in the middle of the longest stretch the day leaves
empty, rounded to the half hour, holding whatever was already in charge
there. Adding a slot therefore changes nothing until somebody sets it to
something, which is the only behaviour that cannot surprise -- and the widest
gap is where a slot is most likely wanted.

The times are `<input type="time">` and the setpoints `<input type="number">`.
Both bring the platform's own picker and the phone's own keyboard, and the
time input displays in the browser's format while its value stays `HH:MM`,
which is the format `set_schedule` takes. The minute precision is the device's
own : the grid could only ever write on the hour.

Edits are local until *Save*, and only the touched days are written. A day
edited back to what it already was is not marked dirty. Writing on every
keystroke would be an API call per chip, against an API that answers a poll
with 429 often enough that `account/account.py` has a backoff for it.

### The card's own language

`hass.language` is the language the user picked in their profile, and it
arrives with every `hass` assignment. The day names come from
`Intl.DateTimeFormat` with it. The times need no help at all : an
`<input type="time">` already displays in the browser's format, which is how
the same card reads `7:00 AM` in English and `07:00` in French without the
card knowing either.

The words that are not dates -- seven of them, plus three refusals -- sit in a
`STRINGS` table in the card, in the five languages `translations/` ships. That
duplicates a mechanism the integration already has, and the reason is that the
frontend cannot reach it : Home Assistant serves an integration's translations
to the frontend under a fixed set of sections, none of which is "a card's
buttons", and inventing one fails hassfest. A table of seven words against a
fetch and a schema fight.

The refusals `checked` and `addSlot` throw carry a `code`, since the message
they raise is written in English and the card says it in the reader's
language. Anything coming back from Home Assistant or the network is repeated
as it arrived.

### The colour scale

A chip is tinted by its setpoint, across the setpoints the program actually
uses rather than the card's `min` and `max`. A week between 19 and 21 would
otherwise be three shades of the same blue, which is exactly the week somebody
opens the card to inspect.

It interpolates between three fixed colours -- blue, sand, red -- rather than
sweeping a hue. Sweeping was the first version, and a week of five setpoints
came out as a rainbow : blue, green, yellow, orange, red, with green reading
as its own category rather than as one step warmer than blue. The middle stop
is sand and not grey because grey is what a chip with no setpoint would be
drawn in, and on most weeks the middle stop is the setpoint the week mostly
sits at.

Two setpoints, which is what most programs have, land on the two ends and the
middle never shows.

### The card edits a zone's periods

A week of comfort periods used to show read-only, whatever held it : the
Alfea's Magellan mirror refuses every write (*issue #236*), and the card
could not tell that week from a zone's on the Overkiz side, which
`set_schedule` does write. So `get_schedule` says `writable: true` for an
Overkiz zone and nothing for the mirror, and the card edits what says so :
two times a period, a cross, a plus up to three, and a day may be left
with none, which is eco all day. `writePeriod` and `addPeriod` hold the
rules `program.day_of` enforces -- an end after its start, 00:00 being
midnight, no overlap, three at most -- so a day is refused on screen. A new
period takes the middle half of the longest stretch left in eco.

Checked in the test HA against the fake : a period added on Monday went
out as one `setTimeProgramById` carrying the whole week. On no hardware ;
the tester's week (2000.1.5b260) was written through the action.

### What is not tested by CI

`tests/test_schedule_card.mjs` holds `writeSlot`, `addSlot` and `inChargeAt`
to the rules above and runs under `node --test`. CI has no javascript job and
is not getting one for three functions, so it is run by hand. The three are
exported, and the class extends a `CardBase` that falls back to a bare class
outside a browser, purely so that file can import them without a DOM.

The rendering is not covered there, and was checked instead by loading the
card into headless Chrome against a stubbed `hass`, driving the real inputs
with real events and reading back what the day became. That harness is not in
the repository : it is fifty lines of scaffolding for a check that is run when
the card changes and never otherwise.

## The service is one house's, and the write is one room's

Capability 7 is the service an air-conditioning room runs -- off, heat, cool,
auto, dry, fan -- and the climate entity wrote its mode there for as long as
there has been one. On a system with more than one room that is wrong, and
visibly so : the outdoor unit runs one service, so a mode set on one room from
Home Assistant left that room drying while the two others cooled, and ten
minutes later the house was still split. The Cozytouch app never does that.

What the app writes, captured off the iOS client on a three-room Naviclim
account, 2026-09-21 :

| Gesture | Write |
| ------- | ----- |
| the service dropdown | `{"capabilityId": 102020, "deviceId": <room>, "value": "8"}` |
| switching a room off | `{"capabilityId": 7, "deviceId": <room>, "value": "0"}` |
| switching it back on | `{"capabilityId": 7, "deviceId": <room>, "value": "3"}` |

**102020 is the system's service**, and writing it on any one room carries
every room of the system with it -- which is the propagation that could not be
found anywhere else. 7 is the room's own state, and the only value that is
genuinely the room's is `0`. Switching a room back on writes the service the
house is already running, never one of its own, which is why turning a room on
*into* a different mode is two gestures there and one write pair here.

So the system's service is written to 102020, and a room's own on and off to
7. Which entity does which settled later -- see the entry on the room's
climate below. A device with no 102020 -- a boiler, a towel rail -- keeps the
write it always had.

### What it is not, which took the whole investigation

The app's call was assumed to differ from ours, and every way it could was
probed with `scripts/probes/probe_write_service.py` before the capture settled it.
None of these is the difference, and none should be tried again :

- **The body.** `{capabilityId, deviceId, value}`, the three fields we send.
- **The route.** `/executions/writecapability`, the one we use.
- **The headers.** The app adds `X-Operation-ID`, `uniqId`,
  `appInstallNumber` and its own `User-Agent`. Sent byte for byte : the room
  changed, the house did not.
- **The device.** Only the rooms implement 7, and the backend decides that by
  `productId` : the hub answers 404 `NoCapabilityImplementationFound` on
  product 96, the thermal zone on product 65.
- **Time.** Ten minutes, unchanged.
- **A refusal we did not read.** The execution reports `state 3, execution
  Done`, and a re-read from the backend gives the room's own value back.
- **A second write in the app.** Nothing overrides `writeCapability` in the
  Android sources, and every service write goes through one call.

The Android app was the map throughout, and it is where the answer was hiding
in plain sight : its enum names 102020 `AIR_MIXING_ACTUAL_MODE`, this project
copied that as `air_circulation_current_mode` until this was found, and the
entry above about the capability corpus records it reading 3 and says *"not
obviously one member either, so it stays raw"*. Its values are the `Service` space exactly -- `0`
off, `3` cool, `4` heat, `7` fan, `8` dry. A name taken from the vendor is
still a guess about meaning.

The row is `system_service` now, in all six translation files. The vendor's
own name is kept in a comment above it, because a report quoting
`AIR_MIXING_ACTUAL_MODE` still has to lead here.

### The general stop is 102020 at 0, and every room follows it to off

The app's service dropdown on a Navizone offers five entries, and the first is
*arrêt général* : the whole system off, every room with it. Home Assistant had
no way to send it. Off on a room's climate entity writes 7, the room's own
state, and that is right for the gesture it copies -- switching one room off.

The 2026-09-21 capture saw the dropdown write 102020 at 8, not at the stop.
The stop itself was read off a diagnostics dump of the three-room Navizone
account taken right after pressing it in the app, 2026-09-28 :

| When | On each of 557, 558, 559 |
| ---- | ------------------------ |
| 11:47:00 | 102020 `0`, the same second on all three |
| 11:47:05 | 7 `0`, 181 `0`, 166 `1`, 341 `1` |

One write, carried to every room, which is how 102020 already behaved at 8 ;
then the rooms themselves go off, and 166 -- the modes currently permitted --
shrinks to bit 0 alone, off. A dump shows state, not the write that caused
it, but a single value landing on three rooms in one second leaves nothing
else it could have been. What starting again does to the rooms is not in the
dump ; it has not been seen.

So the climate entities read off on their own after a stop, with nothing to
add.

### A room's climate is on or off ; the system's service is a select beside it

The app's room page (screenshots from the maintainer, 2026-09-28) has two
controls, and their reach is plain from their shape : a dropdown -- *"Choose
the service for your system"* : System off, Heat, Cool, Auto, Dehumidify --
that moves every room, and a toggle that moves only its own.

Home Assistant has both shapes, and each gets one reach :

- **The select** (`CozytouchSystemServiceSelect`) is the dropdown : 102020,
  its options the room's modes narrowed by 100022 (the same five on 557-559,
  fan removed), in the app's order. "System off" is the general stop ;
  picking a service starts the house again.
- **The climate** is the toggle. For a room reporting 102020 its mode list is
  off and the one mode the house runs -- `[off, cool]` while it cools,
  `[off]` while it is stopped -- rebuilt at each poll. Off writes the room's
  7 at 0 ; on writes into 7 the service the house runs, which is what the
  2026-09-21 capture saw the app write. Asked to turn on while the house is
  stopped, it refuses : 166 permits only off then. Presets (basic, prog,
  override) are the room's own and untouched.

This is the moving mode list the entry on narrowing by 100022 refused for the
season, and the cost it named is paid here on purpose : an automation asking a
room for `heat` fails while the house cools, because the house's mode is the
select's to change. Home Assistant's own turn_on works for free -- with two
modes, one of them off, it picks the other. A device with no 102020 keeps the
whole table.

Five shapes came before it the same day, each dropped by the maintainer :

- **A button** for the stop. No state and no `turn_off`, so no automation or
  voice assistant could switch the house off.
- **A system switch per room**, remembering the last service to turn back on.
  A third control with a third reach, beside a climate whose modes were the
  house's and whose off was the room's.
- **That switch renamed "whole house", plus a `system_stopped` attribute** on
  each climate. The attribute showed only under Details.
- **The same select, the climate keeping every mode.** Its menu mixed two
  reaches : Heat, Cool, Auto, Dehumidify moved the house, Off the room.
- **Every climate mode the house's, off included, and a room switch.** The
  climate's turn_on then fell back on HA's default -- the first of heat_cool,
  heat, cool it has -- and put the whole house in heat.

The capability gets its own type, `system_service`, so the sensor platform
keeps reading it and the select platform can find it : a row names one type,
and `string` is every unnamed capability in the table.

The fake cloud under `scripts/test_ha/` plays the stop the way the dump reads,
rooms included, and a new service reaching the rooms that run ; it plays
nothing else on the way back.

### Capability 91 says where the heat pump sends its water

One report, an Alfea Extensa Duo S, September 2026 : 91 read 1 with the app
showing the floor being heated, and 3 with the app showing the hot water tank
being heated. A 3-way valve does the switching, and that is Atlantic's word
for the id. The row is called `active_circuit`, after what the reading tells
its owner ; the valve is named beside the row for whoever searches for it.

Those two values are all that was seen. A 2 could be cooling, or this model's
second floor circuit ; 0 and 4 and up, anything. None is given a word : a
value `reads_as` does not list shows as its number, which is what the next
report needs to settle it. The row is a diagnostic and starts disabled, as
230 (`dhw_operating_mode`) does, for the same half knowledge.

### The override duration is a list of hours, not a slider

Capability 158 was a number entity in hours, which Home Assistant draws as a
slider: a bar with no marks, the entity name truncated to make room for it,
and a value that can be dragged to 1.4 hours. The Cozytouch app offers whole
hours from one to twenty-four and nothing between, so the slider promised a
precision the device does not have and spent a card row saying so.

It is a `DURATION_SELECT` now, on the same grid the app offers -- 60 to 1440
minutes by 60 -- which is the same control the air-circulation duration
beside it already uses, and which puts the name on its own line.

The raw value was always minutes: the old class divided by 60 to display and
multiplied back to write, and the select writes the minutes an option stands
for. So the device sees the same numbers it always did.

A name is looked up under the section of the platform that registered the
entity, so moving a capability between platforms moves its translation too :
the three `override_total_time*` keys went from `number` to `select` in all
six files, and until they did the entity read as `override_total_time_z1` on
the card. `test_every_name_is_translated_under_its_own_platform` is new for
that -- the completeness check beside it unions every section, so a key filed
under the wrong one always satisfied it. There are no bounds to read from the
device, either : the app hardcodes them, `MAX_MINUTE_VALUE = 1440` and
`MINUTE_SCROLL_STEP = 60` in `BaseCircleDeviceViewModel`, and the capability
enum has a min/max/step trio for air mixing (102022/102025/102026) and nothing
of the kind for the override.

`HoursAdjustmentNumber` had no other row, and `tests/test_capability_coverage.py`
is what said so -- it holds the types the platforms consume and the types the
mapping produces to the same set, and failed the moment 158 moved. The class
and its `CapabilityType` member are deleted rather than left waiting for a
second user.

## Capabilities 160 and 161 are bounds, not controls

`temperature_adjustment_max` (161) arrived as a writable number with a
hardcoded 19-28 range, while its counterpart `temperature_adjustment_min`
(160) was a plain sensor. The pair reads as one thing and behaved as two.

Nothing ever said 161 was writable. The Cozytouch app shows no control for
it : on a room air conditioner it reports exactly 28, which is the ceiling
the app applies to its own setpoint slider. That is what the pair is -- the
window the setpoint may move in, which the app reads and never offers. A
number entity over it writes into the void at best.

So 161 becomes a `TEMPERATURE` sensor like 160, its invented bounds go, and
its translation moves from the `number` section to `sensor` in all six
files. Both are `enabled_by_default=False` : a bound nobody reads yet is
diagnostic, and it was showing up on cards as a thermostat you could drag.

## What the Android app is willing to write

Nothing on the wire says a capability is writable. `CapabilityEntity` is
`(capabilityId, value, modificationDate)` and `WriteCapabilityInput` is
`(value, deviceId, capabilityId)` -- no flag either way, which matches what
`capability.py` receives. There is no read-only bit to read.

What the app has instead is its own call sites. `IGacomaDevice` exposes
`getCapabilityValue` and `writeCapabilitySuspend`, both taking a
`Capabilities` enum member, so every capability the app ever writes appears
as a literal next to a write call. Collecting them gives 87 ids (app
3.31.0), with :

    grep -rh writeCapabilit sources/ | grep -v @Metadata |
      grep -oE 'Capabilities\.[A-Z_0-9]+'

Read it as a lower bound with one gap : jadx folds a few enum values into
unrelated constants it found with the same number (`NSType.TKEY` for 249,
`ScanQRCodeFragment.IOT_HUB_ERROR_RESULT` for 198), so six ids are recovered
from their neighbours in the enum's declaration order rather than read off.
An id absent from the list is not proved unwritable -- it is only never
written by this version of the app, 3.31.0.

Against our own mapping that leaves six capabilities we offer as controls and
the app only reads : 22, 41, 42 (`target_temperature_dhw` and the two eco
setpoints), 152 (`away_mode`), 104047 (`boost_timeout_max`) and 105907
(`v40_setpoint_filled_by_user`). None is on hardware anyone here has, so they
stay as they are until somebody reports one writing into the void. Two ids
run the other way -- 100801 and 100803, ventilation speed and shutter
position, which the app writes and our table does not name at all.

This is what settled 161 : it is read by `ITemperatureFeature` and appears at
no write call site.

## Two things the app does with capabilities we only read

The sweep of the Android app (September 2026) found no missing ids worth the
name -- of the 183 capabilities its feature interfaces read, three are absent
here. What it found instead is behaviour: ids we name, type and then use
less than the vendor does. Two of them are cheap enough to be worth taking
on their own.

### 100078 is a control, and `winkable` says where

`identify_request` was a diagnostic binary sensor everywhere.
`ISettingsFeature` both reads and *writes* it -- `writeWink(true)` makes the
unit announce itself so somebody standing in the room can tell which of three
identical boxes they are looking at. In the app's device list the button is
labelled `report` while idle and `stop` while the unit announces, and it is
the only control in that card using either string. `startWink` awaits the
write and returns `Result.isSuccess`, so the label only turns over on a
server that took it.

Which products get it is not something the device reports.
`GacomaDeviceFactory` picks a class from the pair (own `productId`,
parent's) -- the same rule the rest of this integration already lives by --
and each class carries the answer as a constant. So `model.py` grows
`winkable`, which reproduces it:

| product | class | winks |
| ------- | ----- | ----- |
| `BD0` (41) | `GacomaBD0` | yes |
| `TD1` (53) | `GacomaTD1` | yes |
| `AIR_CONDITIONER_UI` (31-40) | `GacomaAirConditionerUI` | yes |
| `TH_ZONE` (65-94) behind a Navizone, ZoniClim or Split 3S hub | `GacomaTransverseUI`, which extends the above | yes |
| `TH_ZONE` behind anything else | the factory builds none | no |
| `ROOM` (26-30, 97-111) behind a bare air conditioner | `GacomaAirConditionerRoom` | no |
| `ROOM` behind a hub | `GacomaTransverseRoom`, not a settings device at all | no |
| everything else | `GacomaAirConditioner`, `GacomaHDG2`, `GacomaZoniClimHub`, `GacomaThermostatDarwin`, `GacomaCesaV2Generator` | no |

The flag is set only where it is true, the way the other optional flags
work, so it changes 422 model ids out of 2500 and `tests/test_model.py` said
exactly which -- the towel racks, the air conditioner interfaces and the one
radiator.

Two wrong turns are worth keeping, because both are the mistake capability
161 was. The first put the switch on every product: the app hides it on
most. The second put it on `CozytouchDeviceType.ROOM`, reasoning from a
screenshot of the reporter's settings screen showing the button on three
cards named after his rooms -- but the cards in that list are the physical
boxes, `TH_ZONE` devices labelled by their place, and the `ROOM` ids are the
steering slots behind them. Reading a device type off a label is not reading
a `productId`.

The `Atlantic*` classes -- `AtlanticElectricalHeater`,
`AtlanticElectricalTowelDryer` -- also say true and are deliberately not
here. They are `Device` instances, and for those `startWink` calls
`startIdentify(120)` rather than writing anything: 100078 is not the
mechanism, so a switch over it would write into the void.

What the write *does* is a separate question, and the honest answer is that
nobody here knows. It was accepted on the reporter's account and the wall
unit in that room did nothing anybody could see or hear. Either the
indicator is somewhere he was not looking, or the vendor's own control is
decorative on this hardware. The switch ships because the vendor ships it
and the server takes the write ; it does not ship because anyone watched a
light blink. `enabled_by_default=False` is doing some work here.

It stays off either way. The read-only twin sensor.py builds for every
switch keeps the reading that was there before, so the name needs an entry
in the `switch` section *and* the `sensor` one -- which is what
`test_every_switch_key_is_also_a_sensor_key` is for.

### 103150 does not hide the ambient reading

`ROOM_AMBIENT_TEMPERATURE` (117) is what the climate entity shows as the
current temperature, whatever 103150 says.

103150 is `ROOM_AmbientTemperature_Status`, which the catalogue describes as
"the temperature information of the thermal zone valid (case of sensor
failure)". From PR #120 on, the climate hid 117 while it read 0, on the
strength of the Android app's `isCurrentTemperatureAvailable()`. Reading
the app again (3.31.0) showed that only the detail screen of a room calls
it. The home screen tile shows 117 whenever it parses as a number and the
`TEMPERATURE` bit is set in both 100002 and 100024, and never reads 103150.
The Darwin thermostat view does not read it either.

Issue #161 is what that cost: four rooms of six behind one Navizone (559,
560, 561, 1734) read 103150 at 0 and 117 at 26.3-27.7, refreshed within the
same quarter-hour as the two rooms reading 1, with all six off. The climate
showed no temperature at all, which breaks a thermostat card, for a value
the vendor's own main screen displays. Whether 0 means a failed sensor or a
flag the hub sets wrongly is not known ; in the corpus it reads 1 on every
other room captured.

103150 stays a diagnostic binary sensor, disabled by default, for whoever
wants to see it.

### A split's room reads neither 153 nor a temperature the app hides (issue #224)

Two Murao splits behind a CozyBox (rooms 557 and 558) heated -- 181 at 4,
the app's sun icon on both tiles -- and Home Assistant said `idle` with a
room at 0.0 degrees.

*The action.* A room wired 153 as the radiator's element whatever was in
front of it, so 153 at 0 turned the heating action into idle. On a split 153
never moves : 0 on #224's rooms while heating, 0 on the Navizone's while
cooling (*Capability 153 has three states*, above). A room whose 103026
names the split (8) and no electric heater no longer wires it, through
`heatingStatusAvailable`. A radiator room keeps it, and so does a room
naming a split and a heater both, one naming a heat pump or a boiler (never
seen), or one reporting no 103026 (the 2024 Takao captures) : what 153 does
there is not known.

*The temperature.* 117 read 0 on both rooms, unchanged for twelve days, and
the app showed no ambient reading anywhere. Its room tile shows 117 only
with the `TEMPERATURE` bit (1) set in 100002 and 100024 (entry above) ;
#224's rooms read 111 and 0, the Navizone's 1 and 1. A room reporting 100024
with that bit clear now shows no current temperature, through
`currentTemperatureAvailable`, rather than a 0 that a thermostat card plots
as a real reading. Only 100024 is read : it is the one seen clear, and a
room that does not report it keeps 117.

Both rules read what the room declares, never a model id, so they cover any
split behind any gateway. Limits : one account, two rooms, one capture, in
the heating season ; nothing checked on hardware, since the maintainer's
Navizone rooms read 100024 at 1 and are unchanged by the second rule. The
first one does change them : their heating action no longer falls to idle.

### A room's eco mode is the energy saving bit of 217 (issue #246)

Three Takao M2 behind a CozyBox (rooms 557, 558 and 559). The app's Options
tab shows two switches, powerful and eco ; two dumps taken either side of
the eco switch differ on 559 by 100507 alone, 0 and 1, which the catalogue
names `ROOM_bEnergySavingModeEnable`. Home Assistant offered no eco : every
room of an air conditioner carried `ecoModeAvailable` False, decided on the
Navizone rooms and extended to #61's, on the belief that the app had no
availability data for the feature at all.

It has. The Android app (3.35.0) builds its options list from the control
modes, not from the ventilation masks where the earlier reading looked :
the eco option is supported when `AC_ENERGY_SAVING_MODE` (256) is in 100023
(217 where 100023 is absent), available when it is in 217, and written as
100507 at 0 or 1 through the ordinary capability write. The bit was already
named in `_CONTROL_MODE_BITS`.

| capture | 100023 | 217 | the app's Options tab |
| ------- | -- | -- | -- |
| Takao M2 behind a CozyBox (#246) | 3391 | 3331, 1283 on the room that was off | powerful and eco |
| Murao behind a CozyBox (#224) | 3391 | 3075 | powerful alone |
| Navizone rooms (`navizone.json`) | 3083 | 3083 | no eco |

#224 is what picks between the two masks : its rooms declare the bit in
100023 and the app shows no eco switch, so the supported set promises more
than the screen gives, and 217 is the one that matches all three. A room is
therefore given the eco switch when 217 carries 256, read in
`apply_capabilities` beside the other things a room says about itself, and
no model id is involved. A room reporting no 217 keeps False, and so does a
room heated by electric heaters alone (103026) : nothing has shown the app
offering it there.

Limits. 217 is the *available* set and is read when the device is set up ;
if a room gains or loses the bit with the season or the running mode, the
switch follows only at the next reload, and no capture shows it moving --
the #246 room that was off still carried it. #61's 217 was not at hand, so
whether its Fujitsu rooms keep or regain the switch is not known ; the
reporter said the app showed none. Writing 100507 from Home Assistant on a
Takao is untested : the app's call is the same as ours, and the reporter
has offered to try. Nothing checked on hardware beyond the Navizone rooms,
which are unchanged.

### A split's room has presence detection when 217 says so (issue #273)

Overturned on 2026-12-11 by the app's own rule : see *A room's options and
lifestyle setpoints follow the app*. What follows is how the corpus rule
was reached.

The same three Takao M2 as #246, which have no presence detector. Each room
reports 100506 (`ROOM_stUnoccupancyStrategyMode`), so Home Assistant built
a presence switch and an `activity` preset on the climate entity. The
reporter wrote both : the write completes, 100506 reads back at 1, the
preset shows `activity`, and the unit behaves exactly as before. The app
shows no presence control there -- #246's Options tab is powerful and eco,
nothing else.

Reporting 100506 is therefore no sign the room has the feature. What
separates the rooms in the corpus is bit 16 of 217, the control modes a
room has available, which the app's enum calls unexpected events :

| capture | 103026 | 217 | bit 16 |
| ------- | -- | -- | -- |
| Takao M2 behind a CozyBox (#246, #273) | 8 | 3331, 1283 on the room that was off | no |
| Murao behind a CozyBox (#224) | 8 | 3075 | no |
| Radiators behind a CozyBox (#237), five rooms | 128 | 3127 | yes |
| Radiators and towel dryers (#237), five rooms | 128, 256 | 3079 | no |

Every one of them reads 100023 at 3391, bit 16 included, so the supported
set promises it everywhere, as it did for eco. A room that is not heated by
electric heaters alone now gets `presenceModeAvailable` from that bit, read
in `apply_capabilities` beside eco, and the flag gates both doors onto
100506 : the switch (`needs_flag` on its row) and the preset
(`_wire_presets`).

Limits. That the app gates its presence control on this bit has not been
read in the app : the rule is the corpus's, three installations of splits
that all lack the bit and show no control, and no split has been seen with
it. 100024's `presence_detection` bit (4) was not used : no capture sets
it, the radiators of #237 read 9. Rooms heated by radiators alone are left
as they were, bit or no bit. #237's split of 3127 against 3079 fits
radiators with a detector against towel dryers without one, but nobody has
put the app beside that dump, and a radiator losing a detection it is sold
on costs more than a towel dryer keeping a switch that does nothing. A room
reporting no 217 keeps both, having nothing to decide on. Like eco, 217 is
read when the device is set up. An existing install keeps the old switch in
its registry, unavailable, until it is deleted by hand. Nothing checked on
hardware : the Navizone rooms report no 100506.

### A split's room has no heater boost (issue #273)

The same rooms report 104044 (`ROOM_BoostMode`), and so do #224's Murao :
each got a `boost_mode` switch, on by default, beside `powerful_mode`.
104044 is the boost of a room's electric heater (*The powerful mode goes
too, and the room's boost is 104044*) ; a split's own is the powerful
mode, and #246's Options tab shows that and eco, no boost. The Navizone
rooms do not report the id at all.

A room whose 103026 names a split and no electric heater now carries
`boostModeAvailable` False, set where the same test already turns 153 off,
and the row needs the flag. A room naming both keeps the switch, and so
does a room naming nothing, the 2024 Takao captures among them : there is
nothing to decide on.

Limits. Nobody wrote 104044 on a split to see that nothing follows, as was
done for 100506 ; the app's screen and what the id is on a radiator are the
evidence. The boost's companions (103114 to 103119, 104047) are diagnostics
a split's room does not report in any capture, and are left alone. The old
switch stays in the registry, as above.

### A room anticipates its schedule when 217 says so (issue #273)

`schedule_anticipation` (100450) was made a switch on the Navizone rooms,
where the app's toggle was seen writing it (*Capability 100450
`activationProgAnticipation` is a switch*). Every room behind a CozyBox
reports the id too, and got the switch.

| capture | 217 | bit 8, heating anticipation | 100450 |
| ------- | -- | -- | -- |
| Navizone rooms (`navizone.json`) | 3083 | yes | 1, toggled from the app |
| Takao M2 (#246, #273) | 3331, 1283 | no | 0 |
| Murao (#224) | 3075 | no | 0 |
| Radiators and towel dryers (#237), ten rooms | 3127, 3079 | no | 0 |

217 is the set the app reads as available (the eco entry above), and the
split is clean : the bit and a value of 1 on the one installation whose app
shows the toggle, neither anywhere else, rooms on or off. Any room now gets
`anticipationAvailable` from bit 8, radiators included, since nothing in
#237 varies as its bit 16 does ; a room reporting no 217 keeps the switch.

Limits. Maintainer's call on the masks alone (2026-12-11) : no app screen
of a Takao's or a radiator's program has been seen without the toggle, and
100450 at 0 would also be a feature nobody turned on. 217 moves with state
-- the #246 room that was off drops scheduled absence -- so the bit is
trusted here because every room lacks it, not because one does. The old
switch stays in the registry, as above. The Navizone rooms are unchanged.

### The third one, not taken

103034 `room_controls_capabilities` is a mask whose only named bit is
`ANTIFROST = 16`, and the app gates its antifrost control on it. Gating
`antifrost_temperature` (103199) the same way would add nothing: the mapping
already builds it only for a device that reports 103199, and a device
without the feature does not report it. The app's enum names the bit, for
the day something needs it.

## Atlantic named eleven capabilities, and two of ours were wrong

`gduteil/cozytouch#146` corrects two tank temperature names against a list
Atlantic itself published. We carried the same two, inherited from upstream.
The provenance and the eleven ids are in `docs/api-surface.md`; what follows
is what the table does with them.

### 264 and 267

264 was `condenser_temperature` and 267 was `tank_bottom_temperature`. There
is no condenser reading: 264 is the bottom of the tank and 267 is its
average. 265 and 266, middle and top, were already right.

Our own corpus settles it without needing to trust anybody. On model 1368,
264 reads 48.50, 267 reads 52.22 and 266 reads 53.36 -- bottom below average
below top, on one device in one poll. A condenser sitting between the middle
and the top of a tank's own water, every time, is not a reading anyone would
defend. The upstream PR adds live behaviour from a ST CUBE WIFI WM 100L: 264
falls toward inlet temperature during a draw, which is what the bottom of a
tank does and what a condenser does not.

Unique ids are built from the capability id, so an existing install keeps its
entities and its recorder history. Only the displayed name moves -- and it
moves to the truth, which means a dashboard that said "bottom" for 267 was
already reading the average and nobody could tell.

### The four that were missing

234, 278, 281 and 288 are on Atlantic's list and had no row at all. They have
one now, with the name Atlantic gave them.

Only 234 claims a type. "Consigne de temperature de l'eau en mode Boost" is a
temperature, the corpus reads 55.0 on a tank whose setpoints live in that
range, and that is enough for a `TEMPERATURE` row.

The other three arrive as the unverified-encoding row the house rule
describes -- `STRING`, `DIAG`, off by default. 278 is the one that hurts:
"puissance electrique instantanee du ballon" is obviously a power reading and
there is no `POWER` type here to give it, but the corpus holds exactly one
sample of it and that sample is `0`. Nothing in that distinguishes watts from
kilowatts from deciwatts. Naming a unit off a single zero is the failure this
project has a rule against, so the row carries the name and waits for a
reading. 281 and 288 are a demand and a state whose encodings nobody has
seen; one corpus reading each, `0` and `2`.

### 278 is watts

The zero the row was waiting on has a reading now. This repository's #185
reports 278 at `1681` on a Calypso Connecté 240 L, model 1658, sold as TD
240 VS AT 1200M -- a heat pump tank whose name carries its 1200 W element.
1681 W is that element with the compressor running beside it. As kilowatts
it is a power station; as deciwatts it is 168 W, less than the compressor
alone draws. Only watts survives the hardware.

So the row is `POWER` in W, out of `DIAG` and on by default: it is the tank's
live draw, which is what an energy dashboard wants, and a device that does not
report 278 gets no entity either way. Unique ids are built from the capability
id, so an install that had turned the string on keeps the entity and gains a
unit.

The limits. It is one non-zero reading on one model, not set beside a meter,
and Atlantic's own name for it, `DHW_pwrElecTankEstimation`, says it is an
estimate -- the catalogue gives no unit. Other water heaters that report 278
are typed by the same row on the strength of this one.

### What was read and not taken

Issue #129 also records that a capability which disappears from the cloud
reads as `0.0` here rather than as unavailable, because
`Hub.get_capability_value` defaults to the string `"0"` when an id is not in
the device's list. That is still true in this fork, and it is why the May
outage showed every affected tank sitting at 0 °C instead of going blank.

It is left alone here on purpose. Changing the default touches every sensor
on every platform, and telling a real zero from an absent id is exactly the
kind of change that wants its own diff and its own tests. It is the next
thing to do in this area, not a rider on this one.

## The vendor's capability catalogue

Found 2026-09-22. `docs/api-surface.md` carries what it is and which routes
answer; this is why the tables here are not simply replaced by it.

Atlantic's WSO2 devportal serves every API's OpenAPI without authenticating,
and `Magellan_ProductModels` 1.9 declares
`GET /magellan/productmodels/capabilities`. A private-person token reads it:
405 capabilities with name, description, type, unit, bounds, enum members and
an `accessType` bitmask. `capability_table.py` was reverse-engineered from one
user's dump and from the Android app, so this is the first time any of it can
be checked against what the vendor says.

### It is a check, not a replacement

Three reasons the table stays hand-written.

The catalogue names the *capability*, not the *entity*. `ROOM1_AmbientRoom` is
an internal identifier; `thermostat_temperature_z1` is a translation key with
five language files behind it and dashboards pointing at the entity id it
produces. Renaming 228 rows to match Atlantic's spelling would break every
existing install and buy nothing.

It says nothing about which device reports what. `absent_on`, `needs_flag` and
`per_type` exist because the same id means different things on different
products, and `?productid=` narrows the catalogue by product but does not say
that a radiator reads 100506 differently from an air conditioner.

And it is not complete. Three ids the integration ships -- 233, 103450 and
104047 -- are absent from it, all three seen in real dumps. A capability in a
device's report and not in the catalogue is the catalogue being behind, not
the device being wrong.

### What it is authoritative about

The encodings. A bitmask capability is declared as an enum whose Keys are the
bit values, so every `bits` tuple in the table is checkable against it, and
the first check found one inversion and eleven missing bits. Same for
`reads_as`, for units, for bounds, and for `accessType & 4`, which is the
vendor's own list of what may be written -- 217 of the 405, against the 87
inferred from the Android app's write call sites.

Where the catalogue and the table disagree on an *encoding*, the catalogue
wins. Where they disagree on a *name*, the table wins.
### The bits the catalogue filled in, and the one it did not settle

Three rows named one bit each and read the rest as `unknown (N)`, because one
bit each is what a corpus of real values happened to show. The catalogue
declares their whole sets, and on every one of the three the bit already named
agrees with it, so these are gaps and not corrections:

- **224 `dhw_estimation_supported`** -- 2 `water_flow` was right; the other six
  are water, cold water and hot water temperatures, the V40 tank, its energy
  and its power.
- **103034 `room_controls_capabilities`** -- 16 `antifrost` was right; light,
  restriction, central heating and baby care join it.
- **188 `home_services`** -- the first four were right; 256 is away mode.

**100004 and 100021 are left alone**, and that is the interesting one. The
catalogue says bit 1 is `HygroControl` and bit 2 is `TemperatureControl`. The
Android app says the opposite, and says it as literal masks rather than as a
declaration order:

    TEMPERATURE_IS_CHECKED(1),
    HYGROMETRY_IS_CHECKED(2),

Two first-party sources, flatly contradicting each other on two bits. The app
wins here for two reasons. It is what renders the screen a reporter compares
against, so matching it is what makes a bug report legible. And it knows two
bits the catalogue does not -- 64 and 128, the blade positions -- which says
the catalogue's row is the stale one on this particular capability.

Nothing is flipped until a device reports a value that tells them apart: a
unit with hygrometry and without temperature control, or the reverse. Until
then the reading stands as the app has it, and this paragraph is why.

Which qualifies the rule above. The catalogue wins on an encoding where it
is the only source. Where the app contradicts it, the disagreement is the
finding, and neither side is applied on its own authority.

## The catalogue in the diagnostics dump

A dump is what a device report is built from, and until now its capability
section was a list of bare numbers: these ids are named, these are not. The
vendor's catalogue is one request away and answers what every one of them is,
so the dump carries it.

### Every id the account reports, and only those

Two wrong versions were written before this one, and both are worth stating
because each is the obvious answer to the other's failure.

An id nobody has named produces no entity, which is visible the moment someone
looks for it. An id named **wrongly** produces an entity that looks perfectly
fine and reads the wrong thing -- a duration typed as a temperature, a setpoint
whose unit is not what the row claims, an enum member off by one. Nothing in a
dump has ever made that visible, and nothing would, unless the vendor's type,
unit and enum members sit beside ours to be compared against.

So describing only the gaps is out. But the answer to that was "describe all
405", and that is wrong in the other direction: the catalogue covers Atlantic's
whole range -- boilers, heat pumps, ventilation, tanks -- and on the account
this was measured with, 91 of the 405 are reported and the other 314 describe
hardware nobody there owns. Shipping them puts the same two hundred kilobytes
of identical rows in every report on earth, and the catalogue is one request
away for whoever reads it.

What the dump carries is the vendor's answer for **every id the account's
devices actually report**, mapped and unmapped alike. Once for the account
rather than under each device, since two rooms of one installation report the
same ids. One request per dump, never on the poll, and a failure caches empty
and moves on.

Each row is cut down to what a reader needs: the internal name, because that
is what a report can be searched for; the description, because that is what
says what the thing is; the type as a word; whether bit 4 of `accessType` is
set, because writability is the first question asked about an unmapped id and
guessing it wrong is how a control that writes into the void gets shipped; and
the unit, bounds and enum members only where the catalogue states them. A key
present and empty would read as "Atlantic says there is none", which is not
what a null field means.

An id the catalogue does not carry gets no entry, and that is a reading too:
three ids this integration ships are absent from it, all three seen in real
dumps.

### The notice that asks for the file

A dump only helps if somebody sends it, and nothing asked. `repairs.py` now
raises one notice per account when any device reports an id the mapping does
not name -- one for the account and not one per device or per id, because the
answer to all of them is the same single file.

It opens the device report form rather than the issue list. Somebody arriving
from a notice has not decided to write a report yet -- they were told by Home
Assistant -- and a bare list of issues gives them nothing to do. The form is
what says which three things an answer needs, and it now says in its first
paragraph that a notice is a legitimate way to have arrived at it, because
"some capabilities are not named yet" does not sound like "an entity you
expected is not there", which is how the form describes itself.

A second template was considered and dropped: it would have asked for the same
device, the same screenshots and the same file, and a fork in the road is one
more place for a report to end up in the wrong half.

Its text says what the *file* carries, not what the file carries about these
particular ids, and that distinction is the whole of it. The first version
said the dump holds Atlantic's name, description and unit for each id it names
-- true today, since most unmapped ids are in the catalogue, and false the
moment the mapping catches up with it. What is left unnamed then is precisely
what the catalogue does not carry either, and the notice would have been
promising a section that is empty for exactly the ids it fires about. It now
says the file holds what each device reports and what the catalogue says about
the ids it knows, which is true in both worlds.

It is not fixable: there is nothing Home Assistant can do about a missing row.
It says which ids, says plainly that this is a gap in the mapping rather than
a fault on the hardware, and points at the diagnostics download. It clears
itself the moment the mapping names the last of them, which is the whole point
of raising it.

The cost is that an account with unmapped ids now shows a notice it did not
show before, and most accounts have some. That is the trade accepted: the
alternative is the current state, where the people whose hardware is half-read
are exactly the people who never find out.


### Suppressed is not unmapped

`get_capability_infos` has two ways of declining. `None` means nothing in the
mapping knows the id. An empty `CapabilityInfos` means it is known and
deliberately not an entity *here*: a `needs_flag` the product does not have,
an `absent_on` covering its type, a `valid_above` the reading fails, an id in
`SUPPRESSED_CAPABILITIES`, or one of 1, 2, 7 and 8 on a product that reports
it without steering on it.

Both are falsy, and the split that feeds the dump read them the same way. So
a decision was filed as a gap. On the account this was found with, three of
the thirteen "unnamed" ids had rows: 171 and 172, the absence setpoints an air
conditioner reports and does not honour, and 100507, the eco mode the app does
not offer on a room. The notice then asked for a report about ids that had
already been reasoned about, in writing, in this file.

The dump now lists all three groups, and the notice counts only the last. A
suppressed id is listed rather than dropped, because "nobody has named this"
and "somebody decided this" are different answers and only one of them is a
report worth opening.

## Eight ids named from a live account and the catalogue

A dump taken on 2026-09-22, from a HUB Navizone with three room air
conditioners and three ducted zones, reported thirteen ids nothing named.
Three of them had rows and were misfiled (see above). Two are the subject of
their own entries. The remaining eight get rows here, and every one of them is
named from the vendor's catalogue rather than from a reading: the name, the
description, the type, the bounds and the enum members are all Atlantic's.

All eight are `DIAG` and off by default, because a dump proves what a device
*reports*, never what the app lets you *do* with it. None of them is written.

- **17 `ROOM1_ControlSetpoint`** -- the setpoint actually in force, which is
  not always the one asked for: 40 is what somebody set, 17 is what the
  program or an override left running. A heat pump already steers its first
  zone on this id, and there the climate entity claims it before the row is
  reached, so the row only surfaces on products that report it without being
  steered on it.
- **341 `ROOM1_ThermostatOperatingMode_AutoValue`** -- what the thermostat is
  really doing while the setpoint mode is Auto. Its `1` is `Unavailable`,
  which is what it says when the device is not in auto at all, and that is not
  the same as off.
- **347 and 348** -- how many schedule transitions the thermostat can hold,
  daily and weekly. Capability limits rather than readings, which is why they
  are diagnostics and not sensors.
- **100014 `DEVICE_DeviceType`** -- what the device calls itself. A reading
  and not a source: it answers 255 `Unknown` on the ducted zones of an account
  whose hardware `model.py` types perfectly well from its `productId`. Absent
  on zones, which keeps the rule that a zone maps to nothing at all.
- **100100 `Asked_Thermal_Comfort`** -- the mode that was asked for, beside 7
  which is the one running. Two of its eleven members are the vendor's own
  French -- `10 Arret`, `11 Marche` -- and the same account reports the
  literal string `None` on it, which is why it is read and never written.
- **103014 `ROOM_Type`** -- an integer with no enum in the catalogue, so it is
  surfaced as the number it is.

### 103026 says what drives a room, which we had written off as unknowable

`capability.py` says, above `_room_entity`, that nothing a room slot reports
tells you whether the room holds a radiator or an air conditioner, and the
class is built to let the capabilities decide. The catalogue names 103026
`ROOM_ThermalGeneratorCapabilities`: *"Indicates the type of generator linked
in the thermal zone associated to the Room"*, with nine members --
air-to-water heat pump, boiler, air-to-air split, panel heater, towel dryer,
floor heater and two I2G variants.

The account it was found on reads 8, air-to-air split, on all three rooms,
which is what its hardware is.

That is one observation, all of it one kind of gateway, so nothing is rewired
on it here. The row reads the value as a sum -- the members are powers of two
and the name is plural, so a room may sit in front of more than one generator.

And on a second look it buys less than the paragraph above `_room_entity`
makes it sound, which is worth writing down before somebody spends a day on
it. The modes are already narrowed by 100022, so a room that does not declare
cooling does not offer it. The capabilities are already asked for one by one
rather than assumed, so a room without a boost gets no boost. And a room being
called a room, with a neutral icon, is deliberate: it is what the vendor's own
client does, and a room is a room whatever heats it.

What is left is `_AC_ROOM`, which every room inherits regardless of what
drives it -- a `quietModeAvailable` that belongs to an air conditioner, and an
`ecoModeAvailable: False` decided for the rooms behind a Navizone. A room
driven by a boiler or a radiator carries both for no reason. That is the whole
of what 103026 would fix, and a report saying "there is a quiet mode that does
nothing" would find it just as well.

So it stays a diagnostic. If a dump from a room behind a radiator ever shows
16, 32 or 64 on it, the change is to skip those flags in `apply_capabilities`,
where 100022 and 106000 are already read, and nothing else moves.

That dump was gduteil/cozytouch#172 all along : four radiator rooms reading
128, the I2G panel heater. The change is *A room driven by an electric
heater is no air conditioner (issue #190)*, above.

### A capability the chain steers on still needs a row

`_climate_entity` wires ids onto the climate entity -- a fan speed, a louver
position, a zone's setpoint -- and `get_capability_infos` is asked about each
of those ids separately, for the reading that sits beside the entity. Three of
them had no row: 18, 100801 and 100803.

With no row the answer is `None`, which means "nothing in the mapping knows
this id". So a capability the integration understands well enough to *steer
on* was filed as one nobody had ever named: it landed in a dump's unmapped
list, and after the notice was added it would have asked its owner to report
it.

It went unseen because the account it would show up on is one with a Fujitsu
indoor unit reporting a fan speed. The rooms behind a ZONICLIM do not report
100801 or 100803 at all, and no heat pump with a second zone has sent a dump.

`tests/test_capability_coverage.py` now scrapes `capability.py` for the ids it
wires and asserts every one of them has a row. It is a scrape rather than a
list, so a new `somethingCapabilityId = N` is covered the day it is written,
and it asserts the scrape found something before asserting what it found --
a regex that silently stops matching would otherwise pass forever.

The three rows are Atlantic's own: 18 is room 2's setpoint in force as 17 is
room 1's, 100801 is one fan speed (not 350, which names a whole *set* of
speeds), and 100803 is the six flap positions of a Fujitsu indoor unit plus a
zero the vendor itself calls unknown.

## The 631 models that were past the end of the sweep

`model_catalogue.py` was built by asking
`GET /magellan/productmodels/models/{id}` for one id at a time, over
`range(1, 2500)`, because that is what a sweep can do when it has no list to
ask for. The vendor has a list: `GET /magellan/productmodels/models` answers
2299 models in one call.

Two things came out of comparing them. Every id the sweep found is in the
list, with the same name, so the sweep was right about what it reached. And
the list carries **631 models the sweep never reached**, 645 of its ids
sitting above 2500 -- the ADELIS, ATLANTIC and Saturnia ranges, id 2994 to
3652. Every one of them read as `Unknown product (…)` until now.

All of them carry `productId` 0, so nothing here types them; they are typed
from the `modelFamily` a real device sends, which is what that column is for.
What this adds is the name, which is the difference between a device page
headed `Unknown product (3117)` and one headed `ADELIS LINE 1500W BEIGE`.

The walks in `test_capability.py` and `test_snapshot.py` moved with it, from
`range(1, 2500)` to `range(1, 3700)`. Nothing above 2500 is branch-mapped
today, so the mapped set does not change -- but the bound was a sweep's reach
rather than a decision, and a branch added above it would have been walked by
nothing at all.

### The 33 product ids that are still not classified

The same run answered `GET /magellan/productmodels/products`: 123 products
with a name and a family, against the 90 ids `PRODUCT_TYPES` covers. The 33
left over are whole classes -- radiators (8, 9, 10, 23, 42, 43, 48, 116, 117),
towel dryers (11, 12), thermodynamic water heaters (13 to 17, 20, 45, 119),
electric water heaters (18, 19, 118), double-flow ventilation (22, 24), a
ventilation unit (21), and the SIF generators (50, 51, 52) and bridges (114,
115, 120).

They are deliberately left out, for the reason `MODEL_FAMILIES` already gives
about `Double_Flow_Ventilation`: a `PRODUCT_TYPES` entry needs a
`DERIVED_TYPES` row beside it, and that row is a device type *and a set of HVAC
modes*. Naming the type is easy and guessing the modes is not, and a device
that grows entities it cannot drive is worse than one that arrives typed from
its `modelFamily` -- which is what all of these do today, since the families
the products sit in are the families that column already names.

The products table is kept as the check it is: it confirmed the ROOM block
runs 97 to 111 and that there is no gateway at 98, which is its own commit.

### Four enums the catalogue decodes, and one rename

Four rows carried a name and a type and let the value through as the number it
came as, because nothing said what the number meant. The catalogue declares an
enum for each.

- **120** is the rename. It was `boiler_or_heat_pump`, which offered two
  answers to a capability Atlantic calls `ProductType` and gives twelve
  members: the whole range, from a convector to a double-flow ventilation unit
  to a zone controller. The name asserted a choice the field does not make, so
  it is now `product_type` and reads the member. It is a diagnostic and off by
  default, so the rename costs a display name and no history.
- **288** `DHW_stWaterHeaterServiceStatus` -- off, off with frost protection,
  on, on reduced. Four states where a reading of 1 used to be a 1.
- **351** is read as a *sum*, not looked up: the name is plural and the one
  member the catalogue declares sits on bit 1.
- **100300** `ROOM_idxStartOfWeek` -- which day the thermostat counts a week
  from, Sunday being 0. Worth having as a word rather than a number, since
  reading a weekly program depends on it.

## Naming the catalogue, family by family

The vendor's catalogue declares 405 capabilities and the table names 240 of
them. The rest are being added a product family at a time, from the
catalogue's own name, description, type, unit, bounds and enum members rather
than from a capture -- which is a better source than most of the existing rows
have, since those were reverse-engineered from one household's dump.

Every row added this way is `DIAG` and off by default. The catalogue says what
a capability *is*; it says nothing about whether the vendor's app lets anybody
do anything with it, and that is still the difference between a control that
works and one that writes into the void. None of them is writable here, whatever
`accessType` says.

### The units Home Assistant already had

The generated rows turned up units the mapping had no type for -- a burner's
flame current in µA, a flow rate in l/min -- and the first pass dropped them
to a plain reading, which shows a current as a number with nothing beside it.

Home Assistant covers one of the two at the version `hacs.json` declares.
`VOLUME_FLOW_RATE` has had L/min all along, so `FLOW_RATE` joins
`CapabilityType` and no custom unit is invented.

µA it does not: `UnitOfElectricCurrent` on 2025.12.0 is `mA` and `A`, and
`MICROAMPERE` arrives later. A `CURRENT` type was written, and the min-floor
job in CI refused it -- which is the job doing exactly what it is for. The
three ways out were a unit the floor does not know, a division by a thousand
that invents a reading, or raising the floor of the whole integration for one
burner's flame current. None of them is worth it, so 47 is a plain reading and
carries a pointer saying why. It becomes a current the day the floor moves for
a reason of its own.

`CozytouchMeasureSensor` in `sensor.py` reads `displayed_unit_of_measurement`
off the row rather than fixing the unit per type ; an energy counter arrives
in Wh whatever its row shows, and is scaled for kWh. One device class covers several units and the vendor picks per
capability -- kW on one power reading and W on the next -- so the unit belongs
on the row. Home Assistant rejects a unit its device class does not cover,
which is what keeps the override honest.

A type is added with the rows that produce it and not before:
`test_no_platform_waits_for_a_type_nothing_produces` fails otherwise, and it
is right to. The units with no device class at all -- dl/min, cts/kWh -- stay
plain readings.

### The Boiler family, ten ids

Two of them are the vendor's own French inside an English enum: `65 FanStatus`
declares `arret` and `marche`, where `66 DHWCirculatorStatus` beside it
declares `Off` and `On` for the same two states. The entity states read `off`
and `on` for both. An entity's state is not where a vendor's inconsistency
belongs.

`67 QGenFlowFromBurnerPump` is named `generator_flow_from_burner_pump` here.
Its unit is dl/min, which Home Assistant has no unit for, so it is a plain
reading rather than a flow rate converted on a guess.

### The Water Heater family, ten ids

Six of the ten are smart grid: the level the grid is asking for, whether a
power request is live, the power setpoint that comes with it, whether the
cloud has an API to receive requests at all, which of the five request kinds
the tank supports, and whether self-consumption is running. Atlantic spells
`SG` where it means smart grid, and the rows spell it out.

**310 `DHW_ThermalGeneratorCapabilities`** is the tank's half of 103026: what
heats this tank, as a sum -- electric heater, heat pump, boiler. A tank with a
resistor and a heat pump reports both, which is what makes it a sum rather
than a choice.

Three names were not taken from the generator that derived the rest.
`DHW_bSGAPIConnected` came out `dhw_sgapi_connected`, which reads as a word
nobody would search for. `DHW_tWaterSetpoint` is not the setpoint -- 22
already is -- it is the one that applies when no override is running, so it
says that. And `DHW_AbsMinWaterSetpointLimit` is the lowest the setpoint may
be set to, which is shorter said than spelled.

### The Heat Pump family, thirty-six ids

The largest family so far, and the first where the generator's names were all
replaced by hand: it produced `heating_power_consumption_extra1_state` and
`room_comfort_cooling_target_temperature_state_z1`, which say the same things
as `extra_heating_power_z1` and `target_temperature_comfort_cool_z1` and match
nothing else in the table. The zone suffix follows the `_z1`/`_z2` the mapping
already uses.

What they cover: the compressor and its counters, the three external inputs
and what each is wired to, the mixing valves, the backup electric heater in
its two stages, the directional valve and the boiler contact on a hybrid, the
cooling setpoints per zone and per profile, and two consumption counters.

Four value tables are the vendor's own French, and read in English here:
`Arret`/`Ouverture`/`Fermeture` on the mixing valves, `Entree EJP` and
`Entree Heures Creuses` on the external inputs. A fifth thing they do is write
an unknown reading as three dashes, `---`, which reads as `unknown` -- and it
is the *zero* on two of the tables and the last member on another, so the row
is what says which.

`27 HoursRunCompressor` uses `TIME`, which already *is*
`SensorDeviceClass.DURATION` in minutes -- a `DURATION` type was written
beside it before anybody noticed the one that existed had a different name.
The row states seconds instead, which is what the per-row unit above is for.
`58` and `60` are in kWh where the energy type's usual unit is Wh, the same
way the rows that already existed do.

**Id 8 is deliberately not here.** The catalogue calls it
`HeatingPowerConsumptionExtra2State`, a power in kW. `capability.py` treats 8
as one of the four ids that can carry an HVAC mode, and a model that steers on
it gets a climate entity from it. Both cannot be true of the same product, and
which one holds is decided per model by `HVACModesCapabilityId` rather than by
the catalogue. A row would be unreachable wherever the chain claims it and
wrong wherever it does not, so 8 waits for a device that reports it.

`180 ErrorCodeUE` is left undecoded. Its enum is forty-odd entries of the form
`11:Serial communication error`, which is a code and a sentence in one string
and belongs with the fault table in `faults.py` rather than in a `reads_as`.

### Room 2's comfort setpoint was called its eco one

Capability 42 has shipped as `target_temperature_eco_z2` since the table was
written. It is room 2's **comfort** setpoint. Two independent sources say so,
and they were both available before the mistake was made.

Atlantic's catalogue names 42 `ROOM2_ComfortHeatingTargetTemperatureState`,
against 41 `ROOM1_EcoHeatingTargetTemperatureState` which the table gets right.
And the capture corpus settles it without reading a name at all -- on model
211, across four separate captures:

    41 = 15.0    58773 = 20.0
    43 = 15.0    42    = 20.0

41 and 43 pair at the low value, 42 and 58773 at the high one. Eco is the low
one. So 41 and 43 are the eco setpoints of rooms 1 and 2, and 58773 and 42 are
their comfort ones.

The consequence for anybody with a two-zone PassAPC is that the number called
"Target Temperature Eco Z2" writes the comfort setpoint, and there has been no
eco entity for room 2 at all. Both are fixed here: 42 is renamed, 43 takes the
name it should always have had, and 58773 arrives as room 1's comfort setpoint.

What the rename does not fix is the entity id. Home Assistant builds it once
and keeps it, so an existing install goes on calling 42
`number.<device>_target_temperature_eco_z2` while the friendly name and
everything written about it say comfort. Renaming the entity is the owner's
call, and the alternative -- leaving the wrong name in place because the id
would be stale -- is how a wrong reading becomes permanent.

### Both room setpoints that were sensors are numbers

The entry above put 43 and 58773 in their right place by name, and left them
as what they had been : a disabled diagnostic temperature, which reads the
setpoint and cannot change it. #231 (Alfea Excellia Duo AI, model 73, one
zone) has the eco number from 41 and nothing to set comfort with, which the
Cozytouch app does offer beside it.

The catalogue gives 41, 42, 43 and 58773 the same row -- `accessType` 7,
7-28 °C, 0.01 -- so the four are read and written alike, and 43 and 58773
now carry 41's row : a temperature number, on by default, bounded by 160/161
where the device sends them. Model 73 sends neither, so the range there is
the number's default, the same as for its eco setpoint.

What is unseen : a write to 58773 or 43 on hardware. The reporter's dump
lists no refusal, and no one has yet written either.

### The two Fluid-TES families, twenty-three ids

The generator itself and the legacy generation beside it: the DHW service type
and its comfort and eco setpoints, the circulators, the nominal heating and
DHW powers, the second zone's flow temperature and setpoint, its programme
mode and override, the away period's two dates, the fuel tank's capacity and
the RSSI quality.

`342` is the SIF generation's own comfort setpoint and says so in its name,
since 254 already holds the same idea for the rest of the range.

Ids 1 and 2 are in this family and are **not** taken, for the reason 8 was not
taken in the Heat Pump family: `capability.py` treats 1, 2, 7 and 8 as the
four ids that can carry an HVAC mode, and a model that steers on one gets a
climate entity from it rather than a row.

### Everything outside SIF, forty-three ids

The BASE and Hybrid families and the thirty-six ids no family declares at all,
which is most of this batch. Being in no family does not mean being unused --
`DEVICE_ZigbeeMacAdress`, the boost durations, the outside-temperature
compensation curves and four energy prices are all in it -- it means the
catalogue's family list is a partial index rather than a partition.

Two tables are now shared rather than repeated. **359** declares the same nine
members as 103026, the room's thermal generator, so both read
`_THERMAL_GENERATOR_BITS`; the vendor's `Reserved` on bit 1 is left out,
because naming a reserved bit promises it means something. **400** is the
interfaces a device speaks, also a sum: wifi, zigbee, io-homecontrol,
bluetooth, opentherm, modbus.

`107078 GENERATOR_BoilerSwitchType` declares three members and labels two of
them `COP`. Both read `cop` here. The catalogue cannot tell them apart and
neither can this.

The four prices are in cts/kWh, which has no device class, so they are plain
readings. The fuel consumptions are in dm³, which is a litre exactly, so they
are volumes with nothing converted.

`100340 ROOM_OccupancyScheduleSunday_` is a struct and arrives raw: it holds a
start time and an extension, and no capture here has one to check a decoding
against.

This leaves the SIF family, fifty-nine ids, which is the whole of what is left.

### The SIF family, forty-one ids, and the end of the pass

The last of the catalogue. What is left after it is 1, 2 and 8, and those are
the chain's, not the table's.

Ten of the forty-one are `HOME_FirstErrorCodeTable` through
`HOME_TenthErrorCodeTable`: a fixed ten-slot list of active faults, beside the
count in 182 and the most important one in 328. They arrive as numbers. The
fault table in `faults.py` decodes 150, and whether these ten carry the same
encoding is a question for a device that reports one, not for a row.

**210 to 216 look like a program block and are not.** Seven consecutive
capabilities, Monday first, named `DHW_ComfortScheduleMonday` and so on: the
exact shape `PROGRAM_BLOCKS` holds for 196, 203 and 237. The structures
endpoint says otherwise. The three blocks the calendar builds from use struct
1, `ScheduleTransition`, which is a time and a setpoint. These use struct 3,
`ScheduleTimetable`, which is a start and an end and carries no temperature at
all. They are comfort *windows* rather than setpoint transitions, and the
calendar platform, the program sensors and the writing services all assume the
other shape. So they are plain readings, and adding a fourth block to
`PROGRAM_BLOCKS` would need a decoding nobody has a capture for.

The heating curve comes with its two anchor points named after the outside
temperature they are measured at -- the flow temperature at -10 °C and at
20 °C, and two more for cooling at 25 °C and 35 °C -- which is how the vendor
names them and how an installer reads a curve.

### What the pass covered

Every capability in Atlantic's catalogue now has a row, 405 of them, against
the 240 the table held when it started. Nothing that was added is enabled by
default and nothing is writable: the catalogue says what a capability *is*,
and what the vendor's app lets anybody *do* with it is still only answered by
a screenshot.

Three ids are deliberately outside it. 1, 2 and 8 are among the four the chain
reads as carrying an HVAC mode, and a row for one would be unreachable wherever
the chain claims it. Three more go the other way -- 233, 103450 and 104047 are
in the table and not in the catalogue, all three seen in real dumps -- which is
what the notice about unnamed capabilities now means: not "nobody has got to
this yet" but "no source names this, Atlantic's own included".

## `accessType` answers a different question than "can this be a control"

The catalogue carries an `accessType` bitmask -- Read 1, Refresh 2, Write 4 --
and declares 217 of its 405 capabilities writable. The table exposes 63 as
something somebody can set. Nothing about that gap is going to be closed by
reading the field, and here is why.

**It is wrong in the negative.** Two capabilities this integration has written
since before any of this carry `accessType 3`, no write bit: `22
DHW_WaterSetpoint`, the hot water setpoint, and `152 HOME_AwayModeStatus`, the
away toggle. Both work. So the field does not list everything that can be
written.

**It is misleading in the positive.** `172 HOME_AwayHeating` carries
`accessType 7`, and the entry above about the absence setpoint was written
before the catalogue existed: an air conditioner reports it, stores what is
written to it, and never reads it back. The API accepted the write. The
hardware did nothing. That is the definition of a control that writes into the
void, and the field said yes to it.

What `accessType` answers is whether the *API* will take a write. What decides
whether an entity should offer one is whether the *device* acts on it, and
those are different questions. The one endpoint that would answer the second --
`GET /magellan/capabilities/{capaId}/devices/{deviceId}`, the per-device write
rule with `isReadOnly` and the bounds for that device -- is 403 on a
private-person token.

So the 157 capabilities the catalogue calls writable and the table only reads
stay read-only. Turning them on from this field would reproduce the 172 case a
hundred and fifty times over, and each one would look like a working control.

The rule does not change: a capability becomes writable when a screenshot of
the vendor's app shows the control, or when somebody reports that the one we
shipped does nothing. The dump now carries `accessType` per capability, so
that conversation starts from what Atlantic claims rather than from a guess --
which is all the field is good for.

## Issue #121 : an Hybrellia the integration could only half drive

One report, one dump, three separate causes. Nothing here is Hybrellia-only
-- all three are seams that any device of the same shape would hit.

### A weekly program is stored in one of two places

`PROGRAM_BLOCKS` named one first capability per program: 196 for heating, 203
for cooling, 237 for hot water. The Hybrellia's room slot stores its heating
week at **100320-100326** and its cooling week at **100327-100333**, and
reports nothing at 196 or 203. `_reports_the_whole_block` therefore found no
block, built no calendar, and `set_schedule`/`get_schedule` refused the
device -- so the fourteen per-day sensors were the only view, and read-only.

The rest of the machinery was already ready for these ids:
`THERMOSTAT_PROG_IDS` in `capability.py` covers `range(100320, 100334)`, and
`parse_slots` ignores the third element of the `[minute, setpoint, 0]`
triplets they carry. Only the address was missing.

A program is now a tuple of candidate runs, and `stored_in(program, reports)`
picks the one a device holds all seven days of. The runs are tried in order
and the first whole one wins: no dump has ever shown a device reporting two,
and if one ever does, the older address is the one every other reader already
assumes.

Two call sites do not need the device to answer. `hidden_by_a_calendar` and
the 2.2 migration walk every candidate, since they ask about ids rather than
about one device; `device_trigger.py` takes the union for the same reason --
a device holds exactly one run, so the union matches the sensors it has and
nothing else.

`set_schedule` is stricter than it was as a result: it used to write the
block whatever the device reported, and now refuses a device that reports
none of the runs. That is the same condition `get_schedule` already applied,
and the writes it drops were going nowhere.

### The hot-water setpoint bounds are 253 and 252

Capability 22 read its range from 160/161 and 231 from 105301/105304 -- ids a
room slot reports and a tank does not. Both fell back to the generic number
defaults, so the two hot-water sliders offered a range the tank never
claimed.

The Android app settles it. `IDHWFeature.getMinUserTarget()` and
`getMaxUserTarget()` read `DHW_MIN_USER_TARGET` and `DHW_MAX_USER_TARGET`,
which `Capabilities.java` declares as `NSType.MAILB` and `NSType.AXFR` --
jadx resolving the literals 253 and 252 against a DNS constant table that has
nothing to do with this app. `CesaV2SteeringView` feeds exactly those two
into `setMinAbsoluteTarget`/`setMaxAbsoluteTarget`. The dump agrees: 253 = 45,
252 = 65.

That was already known for one model id, 2374, through a `per_model` entry.
It is a `per_type` on `WATER_HEATER` now, which covers 2374 and every tank
after it.

`per_model` was that entry's only user, and it is gone with it. Keying a row
on a model id is the mapping this project spent PR #112 getting out of: the
vendor's app dispatches on the device class, so an id-keyed row is a list
that grows by one with every report and says nothing about why. Every
override left on a row keys on what a device *is*.

### What the app decides to show, and what we did not take

Worth recording since it was read anyway. `DHW_IHM_CAPABILITIES` (336) is a
bitfield -- `V40_STATE_OF_CHARGE = 1`, `MAIN_TEMPERATURE_SETPOINT_CURSOR = 2`,
`SECONDARY_TEMPERATURE_SETPOINT_CURSOR = 4`, `IHM_DATA_INSIDE = 8` -- and the
app gates each piece of its water-drop screen on one bit, the two cursors
additionally on 86 not reading OFF. The reporter's 336 is 10, so the app
shows one setpoint cursor and no eco cursor and no charge gauge.

Nothing was gated on it here. A capability an entity is built from is already
the condition for that entity existing, and 336 would only add a second,
weaker one. It is recorded because it explains what a reporter's screenshot
will and will not contain.

Two names in that enum resolve to id `-100`, `DHW_MODIFIABLE_SETPOINTS` and
`DHW_CHANGEABLE_TARGET`: the app knows the name and the back end never
assigned an id. There is nothing to look for.

### A write was undone by the poll it asked for

The reporter could change a setpoint and not the override duration, and the
difference was never in the capability.

`PENDING_WRITE_GRACE` holds a confirmed write for sixty seconds, so the value
a user set does not flicker back while the cloud catches up. It was applied
in `_apply_pending_writes`, called only from `read_setup_view`
-- the account-wide setup view. The targeted refresh a write triggers goes
`fetch_capabilities` -> `store_capabilities`, which replaced the device's
capabilities wholesale and never replayed the hold.

That path is the one most likely to answer with the old value, since it runs
seconds after the write. `store_capabilities` applies the hold now, which is
where it was always meant to be: whichever poll arrives first, the value the
user set is the value shown until the cloud agrees or the grace runs out.

Why a setpoint looked fine and a duration did not is not settled -- it may be
no more than how long each takes to propagate. The hold is the mechanism that
was supposed to cover both, and it was covering neither on this path.

## Consumption : the day so far, from its own endpoint

The setup view carries no consumption, and MEMORY.md recorded the one route
that does -- `GET /magellan/setups/<setupId>/consumptions?periodicity=daily`
-- as known and left alone, because no device on the account this project is
checked against reports any. `mmnlfrrr/cozytouch`, a fork of the upstream
project, implemented it from a Thermor Duralis ACI HYB (model 393), with a
proxied capture of the iOS app and the app's own tariff screen to check
against. What is here is read from that work, and from its sanitised
fixture, now `tests/fixtures/consumptions_daily.json`. Nothing in this
repository had seen the endpoint answer until issue #190's dump (2026-11-12) :
a CozyBox reading 164 = 2, electric heating, and one series of `type` 1,
`unit` 1, `currency` 101, `mode` 0 on every day, with `zoneId` set to the
room's zone. The sensors read it as the day's energy and cost and skip the
peak and off-peak split, which is what the mode says.

### What the answer is

A list of series, each `type`, `unit`, `currency` and `consumptionPeriods`,
each period `date`, `mode`, `consumedQuantity` and `cost` :

| type | unit | what | mode |
| ---: | ---: | --- | --- |
| 1 | 1 | electricity, kWh | 1 = peak, 2 = off-peak |
| 4 | 2 | water, litres | 0, always with a cost of 0 |

The tariff periods were settled by price in the fork, not guessed : across
four captures mode 2 divides out to 0.1436 EUR/kWh and mode 1 to 0.2157, and
the app's tariff screen shows 0.1438 and 0.2159. `currency` 101 is euros, by
the same screen, and is the only code anyone has seen. `date` is a midnight
UTC. The series also carry `serialNumber`, `deviceId`, `deviceUrl`,
`zoneId`, `category` and `profil` ; on the fork's account `deviceId` and
`zoneId` are null, so a series says nothing about which appliance it is for.
Behind a hub `zoneId` is a room's : see *A series per room* below.

### Why it hangs off the account, and off a device of its own

The route is the setup's, and so is its answer. The request is made by
`CozytouchAccount.refresh_consumptions`, on the account coordinator's beat,
and the sensors are `CoordinatorEntity`s of that coordinator rather than of
any hub. With `deviceId` null there is no subentry to put them under without
picking one, and picking the first would put a household's water on a
radiator. They go on one device named after the setup (`Maison`), identified
by the entry id, with no subentry -- the one device here that is not one
somebody added.

Two series of one kind -- two metered appliances -- are added together, on
the latest day either reports. The fork keyed on the kind alone, so the
second overwrote the first. Adding is the reading that loses neither. Behind
a hub there is a series per room (#237 eight, #291 two) : the setup's
sensors still add them, and each room gets its own (*A series per room*).

### A series per room (issue #291)

Two Divali Neo rooms behind a HUB Cozytouch (1457), `energy_consumption_supported`
(164) at 2 on the hub : the answer is two electricity series, `deviceId` and
`deviceUrl` null, each with the `zoneId` and `zoneLabel` of one room, 28 days
each, `mode` 0 throughout. #190's CozyBox had the same shape with one room,
and #237's Hub IO Sauter with eight of its ten, on peak and off-peak hours ;
nobody had looked at that one's series. So behind a hub a series is a
room's, named by its zone.

A room's series becomes the same sensors on the room's device, energy and
cost, read as the setup's are but from that zone alone
(`consumption.latest_days(payload, zoneId)`). The device is the added one
whose `zoneId` is the series' ; a zone two added devices stand in gets
none, since nothing says which the series would be for, and a gateway in
its technical zone never matches. The setup's sensors stay, the sum of the
rooms : on #190's account the room's and the setup's read the same.

A room reads the newest day of its own series, as the setup reads the newest
of any. On #237's account the series stop on different days -- four on the
day of the dump, three a few days before, one ten -- so the setup's reading
is the sum of the rooms that reported that last day, and a room that has
gone quiet keeps its last day, dated by `last_reset`.

Two things the same answer shows, left as they are :

- The days come in no order (the newest three or four first, then the
  rest ascending), which `latest_days` never relied on.
- The newest day in both series is the day before the dump, taken after 16:54
  Paris time : nothing yet for the day itself. "Today" is the last day the
  cloud has, and `last_reset` says which. Whether these radiators report a
  day only once it is over is unknown from one answer.

What the app's own consumption screen shows per room is unseen : the
reporter's screenshots are of the room's control, options and program.

### Capability 164 says whether to ask at all

`HOME_EnergyConsumptionCapabilities`, which the catalogue describes as "the
consumption available on the system", is a mask : bits 1 to 64 are gas,
electricity and fuel for heating, cooling and hot water, and the two bits
the table adds, 256 and 1024, are heat *produced* rather than a meter. Two
readings line up with what the app shows :

| device | 164 | consumption in the app |
| --- | ---: | --- |
| HUB Navizone (1758), this project's | 0 | none, per its owner |
| Duralis ACI HYB (393), the fork's | 1040 = `elec_dhw` + `dhw_production` | yes |

So a setup where every device reporting 164 sets none of bits 1-64 is not
asked at all -- the Navizone costs no request. One where some device sets
one is asked. One where no device reports 164 is left to the endpoint's
first answer, as below, since two readings do not say that 164 is always
there. The dump carries the reading as `declared`.

What counts as a meter is read off 164's own row in `capability_table.py`,
every member but the `_production` ones, the way `HVAC_MODE_MASKS` is read off
the mode bits : a bit named there later is either a meter or not, and a test
pins the mask so somebody has to say which.

164 decides whether to ask, not what to build : water is in no bit of it
and the fork's device reports water all the same.

### What is built, and when

The sensors are built from the first answer and only from it : energy, and
its peak and off-peak halves only where the series has used both ; cost only
in a currency in the table ; water. A series in a unit other than the one in
the table is left out rather than shown under the wrong one. That first
answer comes with setup's first refresh, which runs before the platforms
load.

A setup whose first answer is an empty list or a 4xx is not asked again until
the entry reloads, since nothing was built to read it : one request per
start rather than 96 a day, for a setup 164 did not already rule out. A
setup that did report keeps being asked through an
empty answer, and a sensor whose series disappears goes unavailable rather
than reading zero.

The endpoint is read every 15 minutes (`CONSUMPTION_INTERVAL`), the cadence
the fork chose : the days are aggregated in the cloud and nobody has measured
how often they move. A failure is logged at debug and changes nothing -- it
does not clear `online`, fail the poll or mark a device unavailable. A 429
arms the account's backoff like any other.

### The state class is TOTAL, with the day as `last_reset`

The fork declared the readings `total_increasing`. That is refused for the
cost : Home Assistant admits only `total` on `monetary`, and logs the pair as
an error. `total` with `last_reset` at the start of the day the reading is
for is also what a daily bucket *is* -- the recorder starts a new cycle when
`last_reset` moves, rather than reading any decrease as a meter swap, which a
cloud revising a day downwards would otherwise be. The energy dashboard
accepts both.

### What the dump carries

The whole answer, the status it came with and what 164 declared, under
`consumptions`, with `serialNumber` and `deviceUrl` redacted. A setup 164
rules out reads `declared: false` and no answer, since it was not asked ; one
that was asked and reports nothing reads `status` 200 and an empty `answer`,
or the 4xx -- the thing worth knowing if 164 ever turns out wrong. The fake
cloud in
`scripts/test_ha` serves a dump's `consumptions` back, moved so its latest day
is today ; `scripts/test_ha/water_heater.json` is a synthetic dump built from
the fork's documented capability values and its fixture, and says so.

### The past days go to the statistics (issue #345)

The sensors record the latest day when the cloud publishes it, often a day
late, so the Energy dashboard showed Monday's consumption on Tuesday. The
answer also carries the month before, unused until then. `account/history.py`
writes every finished day into Home Assistant's long-term statistics, on its
own date, after the poll that brought it. The sensors are unchanged.

What goes where :

- One history per use and per room : `category` 1 is heating and 2 hot
  water, as the accounts read so far use them, `zoneId` the room. Another
  category keeps its number in the id and a neutral name ; 3 is seen on two
  Overkiz accounts and not identified.
- Series alike in type, category and zone are added up. The
  `extensa_s_duo` account has two heating circuits that differ by their
  values alone, `zoneId` null on both. `serialNumber` may tell them apart,
  but every dump masks it.
- The cost has its own history, in the series' currency, which is how the
  dashboard takes one. Water has none : every cost seen for it is 0.
- A day is filed at local noon. The endpoint has no hourly detail, and noon
  exists once on every day, the 23 and 25 hour ones included. `date` is
  midnight UTC and names a calendar day, so it is read as a date and never
  converted.
- The current day waits until it is over at home. A period without a
  quantity is a missing day, a quantity of 0 is a day at zero.

The statistic id is built from the setup's id, not the config entry's :
`cozytouch_cloud:<setup>_<home|zone_N>_<use>`. An account removed and added
again, or carried over from the old domain, gets a new entry and keeps its
history.

There is no copy of the days beside the statistics, because they are that
copy : each row holds its day (`state`) and the total so far (`sum`). An
import compares the answer with the rows held, and rewrites from the first
new or corrected day on. A day the cloud no longer returns keeps its row and
its place in the total. So a restart writes nothing, and nothing has to be
cleaned up with the account : the history stays, as Home Assistant keeps the
statistics of a removed sensor, and is deleted from Developer tools.

An import that fails is not retried on the next poll ; the next answer that
differs, or a restart, makes up for it, since each carries the month.

Checked on a test Home Assistant (2026.11) with `extensa_s_duo`, its days
moved to today : 30 days on their own dates, nothing written by a restart,
then one day corrected, one added late and the oldest gone from the answer,
with the totals right after each. On no real account yet : the Navizone
reports no consumption.

### The setup's tariffs are read and written (issue #262)

The Cozytouch app holds an energy price per setup, which is what turns a
consumption period into its `cost`. The routes are read from the Android
app (3.35.0, 2026-12-10) : `TariffService`, on the same base as the
consumption service, so under `/magellan` :

| Call | Method and path |
| ---- | --------------- |
| list | `GET /magellan/tariffs/?setupId=<setupId>` |
| defaults | `GET /magellan/tariffs/default` |
| create | `POST /magellan/tariffs`, a list of tariffs, answering a list of ids |
| enable | `PUT /magellan/tariffs/<setupId>/enable?tariffids=<ids joined by ;>` |

The first real answer is a dump of 2000.1.1b262, a heat pump's account on
Overkiz, on peak and off-peak hours after a base price (2026-12-10). Both
reads answer 200 to an ordinary account token. What it settles :

- `mode` is 0 base, 1 peak, 2 off-peak, the numbers a consumption period
  carries in its own `mode` ; `consumptionType` 1 is electricity. The
  defaults also list types 2 and 3, one base price each, unidentified.
- The list keeps every tariff the setup had, `active` marking those in
  force : the old base tariff is there, inactive, beside the active peak
  and off-peak pair. So a create adds, and enabling is what replaces.
- `energyPrice` is per kWh in the setup's currency : each period's `cost`
  is its quantity times the price of its mode (0.267 a kWh, 3 kWh, 0.801).
- A tariff has one line, the line one schedule with `day` 7, and a slot is
  a `startTime` alone, seconds since midnight as text. Peak and off-peak
  hours are the two tariffs' starts interleaved : off-peak from "3840" and
  "45240", peak from "0", "27240" and "50640". A base tariff reads one
  slot at "0".

How the app writes, read from its use cases : saving a base price posts
one tariff `{setupId, consumptionType, mode, energyTariffLines}` in a
list, then enables the ids answered, on the setup's id. Saving peak and
off-peak posts both in one list, off-peak first, and enables both. A line
is `{energyPrice, energyTariffSchedules}`.

What the integration does with it, for a setup the consumption endpoint
answers and no other, since the price feeds nothing else :

- reads the list with the first poll, then hourly and after a write ;
- on the installation's device, a number per price (base always ; peak
  and off-peak where the setup has such tariffs) and a select for the
  plan ;
- a price is written as the app does : the plan posted whole, the other
  half's price and both sets of hours copied from the current tariffs,
  then enabled. A price of the plan not in force is refused, since a
  create is followed by its enable and would change the plan ;
- the plan is changed by enabling the current tariffs of the other one,
  no create ; refused where the setup never had them. What the app's own
  plan switch sends was not read.
- The hours are not editable, and a setup with no peak and off-peak
  tariff cannot get one from here : the app sets the hours.

A base tariff created where none exists is posted with one slot at "0",
the shape the server holds ; what the app posts there was not read. The
dump carries both reads under `tariffs` and the last writes under
`tariffWrites`, each with what was posted and the two statuses.

Written on a real account, the same tester's, on 2000.1.2b262
(2026-12-10) : six peak and off-peak prices, each create answering 201
with two ids and each enable 204, the list then reading the new prices ;
and the plan switched to base and back, 204 both times. The pairs a new
one replaced are gone from the list, which holds the old base tariff and
the last pair only, so a setup does not pile them up. A base price set
while on peak and off-peak was refused before anything was sent, as
meant, and read as an error of ours. So the prices of the plan not in
force are unavailable, which closes their input (maintainer, 2026-12-10) ;
the refusal stays behind it, worded in the user's language.
How capabilities 107451, 107452, 107453 and 207451 relate is still open.

### Left alone

- `periodicity=monthly|yearly` exist and answer the same shape. A daily
  bucket is what the energy dashboard wants ; a monthly total is a
  statistic, and Home Assistant makes its own.
- `/magellan/gateways/<id>/consumptions` is what the iOS app also calls.
  Nothing says what it adds over the setup's.
- Capability 269 (`water_consumption`) reads null on the fork's device while
  the endpoint reports the water. The fork stops building its entity when it
  is null ; that is a change to the table with its own evidence, not part of
  this one.

## Which room readings sit in the main section, and which in Diagnostic

Decided by the maintainer on 2026-10-01, from the room page of the HUB
Navizone's air conditioners (557-559) and the dump attached to #157 :

- **102023, air circulation's remaining time, moves out of Diagnostic.** The
  override's remaining time (159) already sat in the main section, and the
  two are the same kind of reading about a control beside them.
- **157, whether an override is running, moves out of Diagnostic and is on
  by default.** It is the state of the override the room page lets you set.
- **100261, a room's absence, moves into Diagnostic.** The rooms follow the
  hub's absence (152), whose switch is the control ; the per-room copy only
  repeats it.
- **153, the heating status, moves into Diagnostic.** It stays off by
  default : it never moves on these rooms.

All four rows are shared, so every device reporting the id moves with them.
Only the Navizone's rooms were looked at.

## A water heater entity for the tanks

Read on 2026-11-12 from a LINEO CONNECTE VM 120L 2400W (model 1959,
productId 47, behind a FLAT/S4 IOTHUB) : a diagnostics dump and the
Cozytouch app's screens beside it. Nothing was written to the tank.

The tanks had a select for the mode (87), a number for the setpoint (231)
and a sensor per probe, and no entity Home Assistant draws as a water heater
or offers to Assist and HomeKit as one. The app's main screen is those same
three things : the setpoint (55 °C on 231), the share of hot water left
(72 % on 271) and the Manuel / Eco+ / Prog tabs (87 at 0).

- **One `water_heater` per tank, built beside the mode select.** It writes
  87 and 231 exactly as the select and the number do, so it adds no write of
  its own. The select and the number stay : automations use them.
- **Its ids are on row 87, not in `water_heater.py`** : a `per_type` on
  `WATER_HEATER` names the setpoint (231), the current temperature (265) and
  the bounds (`_DHW_USER_TARGET_BOUNDS`, 253/252), the way row 102024 names
  the fan's speed. A tank that keeps its setpoint elsewhere needs a row, not
  code, and one that does not report its setpoint id gets no entity.
- **The current temperature is the tank's middle probe (265).** The app
  shows none ; 265 is the closest to the water drawn, and the bottom probe
  (264) reads the cold water coming in.
- **The 22 slider starts off on a tank.** It and 231 both read 55 on the
  Lineo, side by side as two "Température Consigne" sliders. The entity
  writes 231, which the catalogue marks writable and calls the manual
  mode's setpoint ; the app reads 22 and, per its code, never writes it.
  Which one the app's control moves is #215's question. Turned off by
  default, so only new installs lose it.
- **Boost and absence stay switches.** The absence goes through the setup
  PUT and its dates (see *The setup PUT is what sets an absence*), and an
  `away_mode` on the entity would be a second way into that path for no gain.

## The hot-water modes come from 105011 (issue #206)

The mode select offered the per-model `HeatingModes` table : manual,
eco_plus and prog on every tank typed through `DHW` or `HDG2`. The device
says which modes it has on 105011, and the vendor's app builds its list from
it ; #206 has the Android reading and the corpus.

The Lineo confirms it on hardware : 105011 reads 7941 (manual, auto, boost,
absence, antilegionella -- no prog) and the app greys PROG out, while the
select offered it.

- The options of 87 are the writable masks 105011 sets : 1 manual (0),
  2 eco_comfort_schedule (2), 4 eco_plus (3), 8 prog (4). Row 87 names 105011
  as `dhwModesCapabilityId` ; the select and the water heater both read it
  through `declared_dhw_modes`.
- Without 105011 (model 211), or with a mask naming none of the four, the
  table stands.
- `eco_comfort_schedule` is new, for 1376 reading 87 = 2.
- A value outside the list reads unknown instead of the last option the
  select knew. That is every `CozytouchSelect`, not only this one.

### Left alone

- The `OVERRIDES` the mask now reproduces stay until each model's 105011 is
  seen, 1954-1957 first : no dump of them has it.
- 230, permanent or scheduled heating, is #207's. The Lineo adds a reading
  for it : 105012 = 3 (permanently, schedule), a mask the corpus did not
  have ; 230 = 0, which the app shows as "Chauffe autorisée en permanence"
  and, on its Prog tab, "Horaires personnalisés : OFF". The prog sensors
  (245-251) hold the slots of the second choice.
- 105906/105907, the V40 rows, still read as °C. The catalogue says a state
  of charge in % (0-100) and the Lineo reports 75 on both, but the app shows
  no V40 anywhere to check a reading against.
- Only model 1959 was seen. Other tanks get the entity from row 87.

## A tank shows the mode it is in, and the water it has (issue #298)

Read on 2026-12-12 from the tank of an Alfea Extensa S Duo (model 1376,
productId 47, behind a 2303 over Magellan) : one diagnostics dump of
2027.1.2b240, no app screen beside it, nothing written.

Its water heater entity read unknown, with `manual` as its only operation
and no current temperature, and its mode select read unknown too.

- **`domestic_hot_water_mode` (87) reads 2, `eco_comfort_schedule`, and
  `supported_dhw_modes` (105011) reads 32001** : manual, boost, absence,
  scheduled absence, antilegionella, smart grid, on/off, and no
  `eco_comfort_schedule` bit. `available_dhw_modes` (168) reads the same.
  The other 1376 of #206's corpus declared it (32003). The list built from
  105011 was therefore `manual` alone, and the tank's own mode fell outside
  it.
- **The mode 87 holds when the entity is built is added to the list**, where
  it is one of the four written to 87 and the mask left it out :
  `declared_dhw_modes` takes it as `held`. The select and the water heater
  then say what the tank is doing. The option stays offered until the next
  restart ; choosing it writes the value the tank already held. A mode the
  tank enters later, undeclared, still reads unknown until a restart.
- **What the app shows for this tank is unseen.** Whether it offers the
  comfort schedule there, or shows manual over it, needs a screenshot ; the
  tank's `dhw_comfort_schedule_*` (210-216) do hold two ranges a day.
- **The current temperature is `dhw_temperature` (111) where the tank has no
  middle probe (265).** This tank reports no 264-266 and 55.16 on 111, the
  catalogue's `DHW_CurrentTemperature`, "in the generator or in the tank".
  Row 87 names both, `currentValueCapabilityIds`, and the first one reported
  is read : a Lineo keeps 265.

Only this one tank was seen ; the entity was checked in the test HA against
its dump, as the `extensa_s_duo` family.

### The dump masks what names one appliance

The same dump carried the heat pump's serial number under `product_number`
(94) and `serial_number` (335), and the towel rail's under `product_number`
(98), while `serialNumber` on the consumption series was masked. Home
Assistant's redaction goes by key, and a capability's value sits under its
id.

`diagnostics.py` now writes `**REDACTED**`, through `redact_capabilities`,
for the five ids that name
one appliance or one network : 94, 98 and 335, `wifi_ssid` (219) and
`zigbee_mac_address` (100044). An id reported with no value stays null, so
a dump still says whether the device feeds it. `model_name` (88) stays : it
is the product reference a report is read for. The room names (154, 155)
stay too, as `zoneName` beside them does.

## The V40 setpoints are read-only percentages (issue #216)

105906 and 105907 were writable numbers in °C, between 15 and 65 : a raw 75
became 15 + 75 % × 50 = 52.5 °C. That conversion came with their names, off
the Android enum, and no capture ever backed it.

Read on 2026-11-12 from a LINEO CONNECTE VM 120L 2400W (model 1959),
a dump beside the Cozytouch app, nothing written :

- both read 75, and no app screen shows a V40 value, in % or in degrees ;
- the catalogue names them `DHW_V40StateOfChargeSetpoint` and
  `DHW_V40StateOfChargeUserSetpoint`, in %, 0-100, "the V40 state of charge
  linked to the (user) temperature setpoint" : the setpoint restated as a
  charge, not a setting of its own ;
- 105906 changed at the same second as 312, the control setpoint ;
- 271, the charge the app does show (72 %), is the same quantity in %.

So both are percentage sensors, in Diagnostic and off by default. The
catalogue's `accessType` 7 says the API takes a write ; that is not a
control (see *`accessType` answers a different question*), the Android app
only reads 105907, and the app offers none. `TemperaturePercentAdjustmentNumber`
had no other row and is gone.

Existing installs see the two numbers go unavailable and two sensors appear,
off. A V40 control on an app screen would make one of them a setting again.

## Issue #233

### The extended program runs use triplets

A program day is ten slots, and how wide a slot is depends on the run. Two
Thermor Riva 5 on Wi-Fi (model 1560, product 53) refused every pair sent to
100320, state 4 ; the app puts a third number, zero, in each slot of that
run, the empty ones included. Sent that way, both radiators took the seven
days and read them back unchanged.

`SLOT_WIDTHS`, in `program.py`, holds the runs that are three wide, by their
first id : 100320, and 100327, its cooling twin, which no hardware has been
written to. Any other run, 196 and 203 among them, is two wide.

## A domain of its own : the move to cozytouch_cloud

### Why the domain has to change

Home Assistant ships `homeassistant/components/cozytouch/manifest.json`, a
virtual integration named "Atlantic Cozytouch" whose `supported_by` is
`overkiz`. With the same domain, this integration replaces it : it takes its
name and, through the brands repository, Atlantic's logo, so the two cannot be
told apart in the integration list. The Marketplace catalogue (the same
catalogue as hacs/default) does not list an integration that replaces a
built-in one, and the Marketplace asks for confirmation before installing it.
The next releases therefore move to `cozytouch_cloud`, named "Cozytouch
Cloud".

### Why a release in between

Read in the Marketplace shipped with HA 2026.11.1 :

- updating an installed repository whose manifest names another domain fails
  with `domain_changed`, "uninstall it and install it again"
  (`repositories/integration.py`, `_use_integration_manifest`) ;
- uninstalling is refused while a config entry of the domain exists
  (`repository_in_use`, `websocket/repository.py`), which is why the UI
  offers "Delete and uninstall", and that deletes the entities.

`move.py` is the step between the two. Once the update entity of this
repository offers `MOVE_VERSION` or later, a fixable repair appears. Its flow
unloads the entry, creates the same account under `cozytouch_cloud` (same data,
options and subentry ids, plus `legacy_entry_id`), moves every entity
(`async_update_entity_platform`) and device (new identifiers) onto it, and
removes the old entry. A plain uninstall then goes through, and installing
the repository again brings the new domain. Before the new release is offered
the repair does not exist : preparing earlier would leave the account on a
domain nothing installed serves.

Measured on the test HA (HA 2026.11.1, navizone.json, 282 entities), with a
prototype of the new release installed afterwards : the same entity ids and
device ids, and no difference in name, area, labels, aliases, icon, disabled
state, Assist exposure or history. Two traps found along the way :
`async_update_entity_platform` refuses a `new_unique_id` equal to the current
one (in use, by itself), so it is passed only when it changes, which is only
for the consumption sensors, keyed on the entry id. And `async_add` of the new
entry raises `integration_not_found.cozytouch_cloud`, whose fix deletes the
entry ; the move deletes that issue, but it comes back on a restart before
the reinstall, and the reinstall step says not to act on it.

The update entity is found by its `release_url` (HACS and Marketplace) or its
`entity_picture` (Marketplace). The real Marketplace was not exercised :
the test HA has no GitHub access, so the entity was a state set by hand.

### The icon

The brand folder carries Atlantic's own Cozytouch icon and logo, recoloured
from magenta to blue, at the maintainer's request : recognisable as
Cozytouch, distinguishable from the official integration beside it. The
dark logo lightens the word mark, which the blue left unreadable on a dark
background.

### The release job finds the manifest by globbing

`release.yaml` reads the manifest of whichever directory is under
`custom_components/`, so the same job releases the new domain. Betas
themselves are *A beta is a prerelease named after its issue*.

### The release under the new domain (2027.1)

The directory, the domain and the manifest name change ; nothing keyed on
them by a user does. Every unique id keeps its `cozytouch_` prefix
(`UNIQUE_ID_PREFIX`), so the snapshots did not move and a moved entity is
found under the same id. The schedule card is served at
`/cozytouch_cloud/cozytouch-schedule-card.js`, and still at
`/cozytouch/cozytouch-schedule-card.js`, which dashboards hold as a
resource, unless other code answers there (below).

`migration.py` finishes either way in. After the bridge, the entry carries
`legacy_entry_id` and the registries are already moved : it removes the key.
Without the bridge, a cozytouch entry is still there ; the config flow asks
whether to take it over or to add an account alongside. Taking over
disables the old entry if its code still runs, creates
the same account with the same subentry ids, and setup moves the devices and
entities. Both were run on the test HA (navizone.json, 282 entities,
customised first) : the same entity and device ids, no difference in any
field compared, Assist exposure and history kept.

The services answer under both names. `cozytouch.*` runs the same handler
and raises a repair naming the new one, so a script written before the move
keeps working and is told what to change. The LLM tools are renamed
`cozytouch_cloud__…` : Assist reads them fresh at every turn, nothing stores
their names.

The schedule card calls `cozytouch_cloud.*` : through the old names it
would raise the moved-service repair at every use.

### Its beta is 2027.1.1b240

Named after the pull request rather than an issue : none was opened, and
pull requests share the numbering. It is for gduteil/cozytouch's users,
and for anyone here with beta versions turned on, whom 2026.12's
`MOVE_VERSION` (2027.1.0b0) already shows the move notice. The January
release has to be at least the last beta's patch, or HACS shows it as older
to whoever ran the beta (*A beta is a prerelease named after its issue*).

A second one, 2027.1.2b240 (2026-12-10), carries what `main` gained since :
the Overkiz devices and the split into `magellan/` and `overkiz/`. It is
the first build of the split to run on the maintainer's Navizone, whose
install was already on the new domain. 2027.1.3b240 and 2027.1.4b240
followed, so the release is 2027.1.4 : the lowest number above them all.

### Beside gduteil/cozytouch

The upstream stopped at 2026.10.0, and its users are the ones a beta of
this release is offered to, with "run it beside yours" as the pitch. Its
code installs under `cozytouch` and 2026.10.0's entries have this one's shape
(version 2.5, a subentry per device), so the take-over reads them as it
reads ours : on the test HA (2026.11.1, navizone.json, gduteil's main
fetched 2026-12-10), 282 entities and 4 devices moved, a renamed entity
kept its name and its history.

Running both is what #240 got wrong, three ways :

- adding Cozytouch Cloud went straight to the take-over, which disables the
  old entry : there was no way to run both. Hence the menu ;
- the `cozytouch.*` aliases took the names gduteil's services answer to.
  Its registration stops when `cozytouch.set_schedule` exists, and Home
  Assistant replaces a handler registered twice, so either way its own
  `cozytouch.get_schedule` answered "provided by cozytouch, not by
  Cozytouch" on its own entity -- seen on the test HA ;
- both served the card at `/cozytouch/...`. Home Assistant's router keeps
  the first route and does not fail, so this broke nothing on the test HA,
  but which card a dashboard gets depended on the setup order.

So `async_legacy_runs` asks whether code installed under `cozytouch` still
has an enabled entry, and while it does this integration leaves the old
names and the old URL to it. Once that entry is taken over or removed, the
next start takes both back.

### gduteil/cozytouch 1.4 is taken over too

1.4 is what its users run, and its entries are version 1, one per device. A
Calypso owner on 1.4 installed 2027.1.5 beside it and got the login form,
with no word about a take-over (2027-01-01).

Read in the 1.4 tag : its unique ids are `cozytouch_<entry id>_...` where
ours are `cozytouch_<subentry id>_...`, with the same endings, selects
included, and a device is known by the entry id as ours is by the subentry's.
So the entries of one account (same username, whatever its case) become one
entry, and each old entry id is kept as a subentry id : no unique id changes.
`create_unknown` is on for the account when one device had it, since those
entities would be lost otherwise. The password is that of an entry that
still loads. `async_migrate_entry` then runs again, as 1.4's entities
predate its cleanups.

An account already set up under `cozytouch_cloud` is not offered : an update
can leave 1.4's entries behind in error. Somebody who added the account
beside 1.4 deletes the new one first, then adds it again.

Checked on the test HA (2026.11.1) with the real 1.4 installed, every device
of two dumps. `calypso` : 167 of 168 entities kept, the one gone being the
number of capability 312 (`dhw_current_control_target`) that 2.3 removes,
seven devices kept with their ids. `navizone.json` : 106 of 106. A renamed
entity kept its name, and a restart changed nothing. Fifty-nine of the 168
and sixteen of the 106 are things this integration does not build (an eco
switch the device lacks, a setpoint shown as a number) : they stay in the
registry, unavailable, for their history, and their owner may delete them.
Not run on a real account yet.

### The old names carry their own description

Reported on #276 (HA 2026.12.2, 2027.1.2b240), at every start :
`Failed to load services.yaml for integration: cozytouch`. For each domain
with a service it has no description of, `async_get_all_descriptions`
reads the `services.yaml` of the integration of that name, and logs that
error when the integration has none. Once the move is done, `cozytouch` is
Home Assistant's virtual integration, which has no such file ; the
services registered under it are ours.

So each old name is given a description as it is registered
(`async_set_service_schema`), one sentence naming the new service, and the
loader no longer looks for a file. It has no fields : the old names are
for scripts already written, and the developer tools show the new ones in
full. Seen on the test HA (2026.11.1, navizone.json) : the error with the
entry on the new domain and no code under `cozytouch`, none after.

### The repository is called cozytouch-cloud

HACS refuses a default repository with "HACS" in its name : its bot said so
on hacs/default#17831, within a minute of opening (2027-01-01). So
`cozytouch-hacs` became `cozytouch-cloud` the same day, after 2027.1.4.
GitHub redirects the old name for as long as no repository takes it again :
never create another `cozytouch-hacs`.

2026.12's move notice looks for the old name in the update entity's
`release_url` (`move.py`, `REPOSITORY`), or for the `cozytouch` icon in its
picture. Read in the Marketplace shipped with HA 2026.11.1 : it follows a
rename on its next refresh, which changes the first, and keeps the installed
domain, which leaves the second. So the notice should stay there. The HACS
custom integration on an older Home Assistant was not read, and may lose it ;
2026.12 is released and cannot be changed.

### What the Marketplace logs until the release

Also #276 : `mathieuletyrant/cozytouch-hacs changed its domain from
cozytouch_cloud to cozytouch, uninstall it and install it again`, at every
start, on an install that runs the beta. Read in the Marketplace shipped
with HA 2026.11.1 (`repositories/base.py`, `version_to_install` ;
`repositories/integration.py`, `_use_integration_manifest`) : a refresh
reads the manifest of the newest release that is not a prerelease unless
another version was selected, beta versions shown or not, and compares its
domain with the installed one. That release is 2026.12.4, still
`cozytouch`. The reporter's stored selection was not read, and 2026.12.2's
Marketplace was not either. Nothing here can answer it ; it stops with the
first release under `cozytouch_cloud`. The refresh has already read the
releases when it raises, so the update is still offered.

### Left alone

A device trigger saved in an automation carries `domain: cozytouch`, which
now resolves to Home Assistant's virtual integration and finds no trigger.
Nothing can answer for it under that domain ; the release notes say to
re-pick those triggers.

Dropping the old service names is for a later release, once the repairs
have had time to be read.

## What the agent instructions earn : an ablation (2026-12-04)

Every rule CLAUDE.md could state as a check now is one :
`tests/test_repo_rules.py`, `.gitlint`, ruff's D100 and PGH004, a
`ruff format` that formats nothing, `.python-version`. Then the remaining
text was measured. Two real tasks with their answers scrubbed -- #197's
catalogue rows and #213's radiator powerful mode -- each run three times by
a fresh Opus session per condition : A, the text as it was (34 KB loaded
plus five skills) ; B, a domain-only cut (15 KB, no skills) ; C, four
lines. Scored blind out of 10 by probe tests and a Sonnet judge.

Medians A 9.0, B 8.5, C 6.75. The rule registered beforehand kept A, so no
text was deleted. What separated them :

- C typed both unconfirmed rows `BINARY`, 3 runs of 3 ; A and B never did.
  That rule is now `test_a_capability_is_typed_only_once_a_dump_reports_it`,
  and C with that test alone wrote `STRING` 3 times of 3. Its frozen set is
  the rows typed from the corpus, which is not committed ; it only shrinks.
- 17 PR bodies of 18 ran past 200 words, the `pr-description` skill was
  never opened, so CI caps a `claude/*` branch's body at 200 words.
  The check reads the title and the body from the API, not from the
  event : a re-run replays the event as it was, so on #240 a body cut to
  142 words still failed at 249, and only a push could clear it.
- A commit body that states the limits of its evidence came only from text
  (A and B 2 of 2, C 1 to 1.5) : that stays prose.

Never opened in 21 runs : `pr-description`, `release-notes`, `steward`,
`verify-cozytouch`, `CODING_STANDARDS.md`, `docs/research/`,
`docs/scheduling.md`. No task here triggers the last three skills, so this
says nothing about them.

## Home Assistant 2026.12's deprecations (issue #248)

A reporter on 2026.12.0 sent two warnings from the log, read off the code
rather than tested. Starting the test Home Assistant on 2026.12.0 with
`main`'s integration (2026-12-05, `navizone.json` and `water_heater.json`
with a setpoint added) logged four, all from code here :

- `CozytouchWaterHeater provides the deprecated _attr_temperature_unit`,
  breaking in 2027.11 -- already logged on the pin, 2026.11.1, where the
  water heater gained its `native_` names ;
- `DeviceInfo.update()`, `DeviceInfo.keys()` (the `**` of setup's
  registration) and `DeviceInfo['name']` (the cloud sensor), breaking in
  2027.12 : a device info has been a dataclass since 2026.11, and 2026.12
  deprecates reading or writing it as a mapping.

The unit tests saw more, because they read entities the way the old API
spelled them : `current_temperature` and `target_temperature` are deprecated
on a water heater since 2026.11, for `native_current_temperature` and
`native_target_temperature`.

### A device is described as keywords

`device_fields` returns the description as a plain dict, and it is the only
form anything here manipulates : setup unpacks it into
`async_get_or_create`, `device_info_for` builds the `DeviceInfo` from it in
one call, the cloud sensor overrides `name` on the dict before building its
own. `via_device_info` returns the link the same way. A `DeviceInfo` is
built and handed to Home Assistant, never read back or edited.

That is the one form both ends of the supported range read the same : below
2026.11 `DeviceInfo` is a TypedDict, so `DeviceInfo(**fields)` is the dict
itself ; from 2026.11 it is a dataclass, and keyword construction is what it
is for. No version check is needed. The tests read what a device info
declares through `_harness.declared`, which takes `as_dict()` when there is
one and the mapping otherwise.

### The water heater picks its names from the base class

`native_temperature_unit` and its siblings arrived in 2026.11 (the pin has
them ; 2025.12 has not), and the floor is 2025.12, so `NATIVE_TEMPERATURES` reads whether
`WaterHeaterEntity` has `native_temperature_unit` -- the attribute itself,
not a version, as `_VIA_DEVICE_ID_SUPPORTED` does -- and the class declares
the unit and the two temperatures under the one set of names the running
release reads. Declaring both is not an option : from 2026.11 the old names
are descriptors that warn when a subclass provides them.

The climate's `_attr_temperature_unit` is not deprecated in 2026.12 and was
left alone. The branch goes when the floor reaches 2026.11, and Home
Assistant removes the old names in 2027.11 either way.

Checked on 2026.12.0 (tests and a running instance, no deprecation logged),
2026.11.1 (the pin, tests : the water heater's warning gone too) and 2025.12.0 (the floor, tests and a running instance).
Nothing of this is device-specific ; the water heater path ran on the
Duralis fixture, not on hardware.

## A week of occupancy states is a program too (issue #278)

### What the thermostat holds

#278's connected Atlantic thermostat (model 1505, room slot 557, CozyBox
2449) reports no heating run at 196 or at 100320, so `get_schedule` refused
it. Its program is the one the app calls lifestyle : a state per slot at
`lifestyle_prog_monday` (100334) to `lifestyle_prog_saturday` (100339) and
`lifestyle_prog_sunday` (100341), and a setpoint per state at
`absence_programming_state` (100196), `night_programming_state` (100197)
and `presence_programming_state` (100198). The reporter's Monday reads
`[[240,1],[480,2],[1080,1],[1320,3],[0,0],...]`, ten pairs.

Read in the Android app (3.35.0, 2026-12-11), not on hardware :

- a day is ten `[minutes, state]` pairs, sorted, padded with `[0,0]` ; the
  app reads Sunday at 100341 and never reads
  `occupancy_schedule_sunday` (100340) ;
- the states are 0 undefined, 1 occupied, 2 unoccupied, 3 forced occupied,
  4 forced unoccupied ; the app draws 1 at the presence setpoint, 2 at the
  absence one and 3 at the night one, and gives 4 no temperature ;
- a setpoint is a JSON `[temperature, offState]` ;
- eight slots a day, sixty minutes apart at least, on a fifteen minute
  step ; before a day's first slot the previous day's last one holds ;
- it writes one day per `writecapability`, on the day's own id.

So the states are named after the setpoint they ask for : `presence`,
`absence`, `night`, and `forced_absence` for 4, which is read and written
back but has no level. `offState` is passed on as `off` and nothing reads
it : its name is all that is known of it.

### Three shapes, one class each

A program now comes in three shapes, and `program.py` has a class for each :
`SetpointWeek` (the runs at 196, 203, 100320 and 100327), `PeriodWeek` (the
Alfea's comfort periods) and `OccupancyWeek`. `held_program` says which one
a device keeps, setpoints first as every reader assumed before, and the
services ask the class for what they used to work out themselves : the
capability of a day, the slots a day may hold, what `get_schedule` answers
and the value a day is written as. An occupancy week is looked for under
`heating` only, which is what the app's own names say it is.

`get_schedule` answers `kind` and `writable` for every program, `limit` for
those made of slots, and `levels` for an occupancy week. The card reads
those and nothing else about the device : it draws a slot carrying a
`state` as a choice among the levels, and has no rule of its own about
occupancy. A slot read back carries both its state and the temperature of
its level, and `set_schedule` takes it as it is, so the answer of one is
still the input of the other.

### What was left alone

- The calendar is read-only : an event's title is a state and a
  temperature, and only the state is the program's.
- The three setpoints stay raw diagnostic strings. Writing one is the same
  `[temperature, "0"]` the app sends ; no entity does it yet.
- The Assist tool lays a temperature over a day, which an occupancy week
  refuses by name.
- A device reporting both a setpoint run and an occupancy week keeps the
  setpoint run. None has been seen ; which one runs would be a mode, and
  `system_setpoint_mode` (217) has a bit for each.

### What the reporter's thermostat did with it

On 2000.1.1b278 (dump of 2026-12-11, HA 2026.12.2), the program is on the
room slot (557, product 26) behind the CozyBox, not on the thermostat
device (1505). The card wrote two days, `lifestyle_prog_monday` (100334)
unchanged and `lifestyle_prog_saturday` (100339) with its first slot moved
from 06:00 to 06:15 : both executions ended Done, the dump lists no refused
write, and the reporter saw the change in the Cozytouch app once reopened.
Moving it back from the app showed in Home Assistant at the next poll.

The setpoints read `[18,0]`, `[18,0]` and `[20,0]` (absence, night,
presence) : numbers both, where the app writes the second as a string. The
room declares the app's limits itself : 306 reads 8, 295 reads 15 and 296
reads 60, and `system_setpoint_mode` (217) reads 3079, bit 4 set, which
Atlantic's catalogue names `OccupancySchedule`. So the limits are read
from those three capabilities, and the app's constants are what is assumed
where a room does not declare one ; a day never holds more than the ten
pairs it is stored in.

One room, one firmware. State 4 and a setpoint with `offState` at 1 are
still unseen.

### Which other rooms it reaches

The families compared before and after (2026-12-11) show the same week on
rooms nobody reported it for : the ten rooms of Sauter radiators behind a
Hub IO Sauter (#237) and the four rooms beside the Calypso (#68) report
100334-100339 and 100341, no setpoint run, and `system_setpoint_mode` (217)
with bit 4 ; the Takao and Murao rooms report the run at 100320, no
occupancy day, and lack the bit. So each of those fourteen rooms gained a
heating calendar, `get_schedule` and the card, read from their dumps and
written to none of them. Across the fixtures the days and bit 4 go
together, both ways ; nothing reads the bit, the days being what is needed.

Three other pages differed by an icon not yet drawn (Takao, Alfea S, Naema),
with no state behind them : the harness, not the change.

## The licence is MIT (2026-12-11)

The Marketplace catalogue (hacs/default) takes a repository only with a
licence GitHub identifies and OSI approves, and with the HACS action passing
with no check ignored. This repository had none : it started as a fork of
`gduteil/cozytouch`, which ships no licence, and the validation ignored
`license` for that reason.

Maintainer's call, 2026-12-11 : the code has been rewritten since, so MIT,
without asking upstream. Measured the same day with `git blame -w -M -C` over
the Python under `custom_components/` : 17 556 lines by the maintainer,
1 744 still by gduteil (mostly `magellan/sensor.py`, `climate.py`, `hub.py`,
`account.py`, `switch.py` and `config_flow.py`), about 200 by everyone else.
Translations and `strings.json` were not measured. The notice reads "and
contributors" for those lines ; nobody was asked.

MIT rather than Apache-2.0 (Home Assistant's own, with a patent clause
nothing here needs) or GPL-3.0 (copyleft over lines whose author was not
asked) : it is what most of the catalogue uses and asks nothing of a
contributor.

The review of hacs/default#17833 (2027-01-01) did not take that as enough :
code from a repository with no licence needs its author's permission, or a
rewrite. The maintainer chose the rewrite ; the next entry is what it covered.

### The inherited lines were rewritten

2027-01-01. `git blame -w -M -C` over `custom_components/`, blank lines left
out, counting who came before the MIT notice (gduteil, and the contributors
whose lines arrived with the fork or before the notice) :

| | before | after |
| --- | --- | --- |
| Python | 1 333 of 18 989 | 357 of 18 301 |
| JSON | 880 of 6 967 | 871 of 6 967 |

What was written again is every function, class and comment that decided
something : the platforms of `magellan/`, `hub.py`, the setup view's reading
in `client.py`, the login and the absence in `account.py`, the forms, the
width of a program slot, and the passages of this file that came from
elsewhere. Lines of contributors who came after the notice are under it
already, and were left.

What was left, on purpose, because there is no other way to write it or
because it is not ours to choose : imports, signatures Home Assistant
dictates, Atlantic's own field names, routes and mode numbers, the list of
platforms, enum members, and the one to four word labels of `strings.json`
and its translations (the keys are entity ids' and the labels are on people's
dashboards). Nothing was reordered or renamed to change an author's name on a
line ; the count is a measure, not the aim.

A rewrite by somebody who has read the original is not the same thing as a
permission from its author, and this entry does not claim it is.

It is also a tidier shape. `CapabilityEntity` (`magellan/entity.py`) gives
each platform its identity, name, category and icon, where each used to
repeat it ; `magellan/readings.py` holds the encodings as functions of the
string ; an entity reads the device when asked, where each kept a copy of its
last value. That last one shows : before the first update an entity used to
say 0, off or its first option, and now says what the device reports. Unique
ids, names, strings and defaults did not move : the snapshots are unchanged
and the families compare the same.

`brands` is no longer ignored either : the check accepts the integration's
own `brand/icon.png`.

### The manifest's categories

The HACS action warned that the manifest named no category. Three, the
most the key takes, all under `climate`, first one primary :
`heat_pumps_air_conditioning`, `water_heaters`, `thermostats_heating`.
They describe the products (air conditioners and heat pumps, tanks,
radiators and towel rails), not the entities. Not `hubs_protocols`, which
core's `overkiz` uses : that one brings in blinds, alarms and lights, this
one only heating and hot water. Values read in the manifests of HA
2026.11.1 ; the floor's loader ignores a key it does not know.

## The families are compared before and after (2026-12-11)

The tests pin the tables ; `verify-cozytouch` shows one page of one dump, by
hand. Neither says what a change did to an installation it was not about,
which is how a Takao fix reaches a room of radiators. So the corpus was
sorted into the installations it holds whole dumps of, and each became a
fixture `scripts/test_ha/families.py` photographs on every change :

| Family | Dump | What only it carries |
| ------ | ---- | -------------------- |
| `navizone` | the maintainer's | ducted rooms behind a Navizone, the one set checked on hardware |
| `takao` | #246 | split rooms with the eco bit of `system_setpoint_mode` (217) |
| `murao` | #224 | split rooms without it, `heating_status` (153) at 0 |
| `sauter_radiators` | #237 | rooms that are heaters (`thermal_generator`, 103026), ten of them |
| `divali_neo` | #291 | heater rooms behind a HUB Cozytouch (1457), on the lifestyle program (`prog_mode`, 184, at 1), a consumption series per room |
| `riva` | #233 | radiators with no gateway, extended programs |
| `alfea_s` | #110 | a heat pump over Magellan, its water circuits (TESC) |
| `alfea_duo` | #229 | a PassAPC heat pump over Overkiz : tank, heating and cooling zone |
| `alfea_extensa` | a tester's | the same on an account that lists no Magellan device at all |
| `naema` | #252 | a PassAPC boiler over Overkiz, and a towel dryer the setup lists |
| `duralis` | synthetic | a tank whose setup reports consumption |
| `calypso` | #68 | a thermodynamic tank behind its interface, beside a hub |

Not there, for lack of a whole dump on this tracker : a gas boiler over
Magellan, a thermostat, a towel rack, the Lineo, #190's OROSI (its dump was
pasted, not attached).

**The Overkiz families carry their own Overkiz setup.** The fake cloud
answered every account with one made-up heat pump, so a boiler and a heat
pump showed the same pages. A fixture may now hold `overkizSetup` in the
API's own shape, and the fake serves it : rebuilt from this integration's
dump (#252, the tester's) or taken from the official `overkiz`
integration's diagnostics of the same account (#229), gateway and addresses
replaced, every state that names or places the hardware set to `TEST`. The
made-up setup stays for a dump that has none, which is what
`verify-cozytouch` drives writes against ; the fake's command handling was
written for it and is not claimed to fit a real setup's states.

**Before against after, not against stored pictures.** A committed baseline
would be megabytes of PNG rewritten by every Home Assistant bump, and its
diff unreadable in a pull request. The base branch's integration is in git ;
running it costs a few minutes for the eleven families (2026-12-11, four
cores) and compares like with like : same Home Assistant, same fake, same
fixtures, same browser.

**What makes two runs of the same code equal**, each found by comparing
`HEAD` with itself until every page matched :

- the device page's activity log and every relative time are hidden, in the
  page before it is measured and not only in the picture : the log is a row
  taller or shorter from a run to the next ;
- a series is read after the first poll, seen in a timestamp sensor moving.
  The `Cozytouch` connectivity sensor has no state until then, a minute
  after setup ; that is how the integration behaves and was left alone ;
- devices are ordered by name, and a fixture numbers two devices that would
  read the same (the two Rivas), since the `_2` of an entity id follows the
  order Home Assistant registered them in ;
- the browser paints every tile whole (`--disable-partial-raster`), as told
  below.

A calendar entity still follows the clock, so a run across a program's slot
boundary can differ on `calendar.*` ; running that family again settles it.

**A dialog's icons were painted two ways (2026-12-12).** Four runs over two
days reported one to five families changed with no state differing, never
the same ones : each time one dialog of a climate, a water heater or an
Overkiz zone, 6 to 20 pixels in the icon row of its mode controls, and more
of them on a busy machine. Reproduced on the Takao fixture with six busy
loops beside it : the same dialog, shot from a fresh browser each time, came
out in two pictures, once in three, the odd one from one shot in twelve to
four in ten. What was ruled out, and how :

- not the data, nor an icon still loading : the differing pixels are the
  icons' antialiased edges, two to six grey levels apart, invisible at any
  zoom ; the icons' paths were all there when the page went idle ;
- not layout : every icon and each of its ancestors had the same rectangle
  and transform in both pictures ;
- not an animation still running : none was, the picture did not change
  over a further 1.5 s, and a browser told to reduce motion did it as often
  (2 of 8) ;
- not the raster threads racing : one thread did it too (1 of 8).

The odd picture went away as soon as the page was painted again from
nothing -- the viewport made a pixel wider and back gave the common picture
ten times of ten. So it is paint kept from an earlier state of the dialog :
Chromium repaints only the rectangle that changed inside a tile and keeps
the rest, and which earlier paint there was to keep depends on how the
dialog's opening fell across frames, which is what the load moves. With
`--disable-partial-raster` every tile is painted whole, and 38 shots of 38
under the same load were the common picture. Then `compare --base HEAD`
over the thirteen families, which had 5 changed with four busy loops before
the flag : identical with four, with six and `scripts/check.sh` running
beside it, and idle.

Dropped : `--deterministic-mode`, with which a screenshot never returns
here (Playwright 1.63, 30 s timeout) ; the resize, which works and says
nothing of why ; a pixel tolerance, which the smallest real change -- one
icon for another -- would fit under. The device pages never showed it :
`--whole` resizes them before the picture, which paints them afresh.

**The seven new fixtures are reporters' dumps with the people taken
out** (the Navizone's was cleaned by hand, the Duralis is synthetic) :
`fixture_from_dump.py` renumbers ids, renames zones and devices, replaces
the text capabilities and the units' `zigbee_mac_address` (100044), and
reads its output back for every original before writing it. It caught the
zone labels inside #237's consumption series and the device id inside
#229's, which an edit by hand would have left.

**The pictures are one comment on the pull request**, served from a branch
of their own : `family-shots/pr-<n>`, one commit with no parent and nothing
but images, rewritten at each run, never merged, and kept once the pull
request is merged : the comment's images are served from that commit, and
a deleted branch takes them with it. A pushed branch is the one
thing the web session's proxy lets through, and the comment addresses the
images by commit, so it never shows a stale copy. A pull request for the
pictures, against the code's branch, was tried first and dropped the same
hour : two pull requests for one change, one of them never to be merged,
was more to hold than the pictures are worth. uploads.sh, which carried
screenshots until then, was removed the same day at the maintainer's
word : a token to hold in every environment, and a third party between a
picture and its pull request.

A changed page is published under a number, `changed/1.png`, its name
kept in the caption. On #315 (2026-12-14) the comment came back with two
of its three changed pages as escaped text, the tag wrapped in backticks :
`atlanticelectricaltoweldryer.png` and
`pagosa--water_heater_pagosa_chauffe_eau.png`, while `pagosa.png` and
every sheet showed. The script wrote the same tag for all three ; what
rewrote two is between `gh api` and GitHub, unread. A Markdown image
fared worse, every one rewritten. Short names came back whole, and that
is all that is known : the length is the guess, not a finding.

The job is green on a difference : most pull requests mean to show
somewhere. `--check` is for the ones that must not.

**In CI it runs on a label, `family-shots`, not on every push.** The first
day it ran on each push that touched the integration or the harness : six
minutes a run, seven runs cancelled by the push after them before one
finished. Labelled, a pull request gets the pictures when somebody wants
them and at each push after that, as the `ai-review` label works.

## A room's options and lifestyle setpoints follow the app (gduteil/cozytouch#228)

Two Divali Neo radiators (THZONE 1505 and 1506) behind a HUB Cozytouch
(1457), rooms 557 and 558, from a setup view the reporter anonymised by hand
(2026-12-10). The rooms run on their own week : `prog_mode` (184) at 1,
`system_setpoint_mode` (217) at 3103, seven days of `[minute, level]` in
`lifestyle_prog_*` (100334-100339, 100341), and a setpoint per level in
`absence_setpoint` (100196), `night_setpoint` (100197) and
`presence_setpoint` (100198), each a pair : `[15.5,0]`, `[17,0]`, `[19,0]`.
The three were raw strings under Diagnostic, off by default ; the reporter
asked where the comfort and eco setpoints, the open window detection and
the current mode were. The same three ids are on #237's Sauter rooms and on
the four radiator rooms of #68's dump, and on nothing else in the fixtures.

Everything below was read in the Android app 3.35.0 (2026-12-11), in the
class behind every hub's room (`GacomaTransverseRoom`) and the features it
implements. None of it was written to a device.

### The lifestyle program

It is offered when both 100023 (supported) and 217 (available) carry the
lifestyle program, bit 4 ; `lifestyleProgAvailable` is that, and a room
reporting no 217 keeps the entities.

A level's setpoint is `[temperature, off]`. The app reads the second member
as "off" when it is 1, and writes the pair whole, the temperature a number
and the flag a string : `[20.5,"0"]`. Its picker offers half degrees between
the room's heating bounds (160, 161) ; absence stops at the lower of 19 and
presence less one. Absence and night can be off, presence cannot.
`LevelSetpointNumber` reads and writes that, keeps the off flag the level
reports, and offers no way to set it : how the device takes an off level is
unseen.

A day of the week is ten `[minute, state]`, padded with `[0,0]`. The states
are 1 occupied, 2 unoccupied, 3 forced occupied, 4 forced unoccupied ; the
app shows 1 as presence, 2 as absence, 3 as night and anything else as
presence. At most 8 a day and 56 a week, an hour apart, on quarter hours.
The dump agrees for 1 : both rooms' `target_temperature` (40) last moved to
19 at 1796898607, a Thursday at 11:30 in Paris, and Thursday (100337) reads
`[[390,1],[540,2],[690,1],[1380,3]]`. The week stays seven raw sensors
here : a calendar over it is its own change.

### A room's options

The app lists seven, each shown on a bit the room itself reports :

| Option | Capability | Shown when |
| ------ | ---------- | ---------- |
| open window detection | `open_window_detection` (104050) | 100024 carries bit 2 |
| unexpected events | `unexpected_events` (100103) | 217 carries bit 16 |
| heating anticipation | `schedule_anticipation` (100450) | 217 carries bit 8 |
| adaptive planning | `adaptive_planning` (100102) | 100024 carries bit 32 |
| powerful | `powerful_mode` (100505) | 100004 carries bit 8 |
| presence detection | `presence_mode` (100506) | 100024 carries bit 4, and 217 not bit 16 |
| energy saving | `eco_mode` (100507) | 217 carries bit 256 |

It also greys unexpected events off the program, and anticipation and
adaptive planning in manual ; Home Assistant keeps the switch.

Anticipation and energy saving were already on these bits. Three change :

- 100102, 100103 and 104050 are switches where the bit is, and the
  diagnostics they were elsewhere (`ROOM_OPTIONS` in `capability.py`). #237's
  rooms read 104050 at 1 with 100024 at 9 : no bit, no option in the app,
  no switch here.
- **Presence detection takes the app's rule, which overturns #273's.** That
  one was a corpus rule, the switch on bit 16 of 217, and left rooms heated
  by radiators alone. The app has it the other way : bit 16 is unexpected
  events, which *replaces* presence detection. No room in the corpus passes
  the app's test (100024 is 0 on the splits, 9 on #237, 47 with bit 16
  here), so #237's radiator rooms lose the `presence_mode` switch and the
  `activity` preset, and read `basic` where they read `none`. A room
  reporting no 217 keeps both.
- Powerful is left on what it was : 100004's bit is not what decides it
  here today, and no report asks.

### The reporter's own app (issue #291)

The reporter's screenshots, 2026-12-11, are the first app screens seen for
these rooms, and they agree with the reading on every point. The Options
tab lists open window detection (on), unexpected events, heating
anticipation and adaptive planning, and neither presence detection nor an
eco mode : 217 reads 3103 there, bits 8 and 16 set and 256 not, and 100024
reads 47. The program's legend gives presence 19.0, absence 15.5 and night
17.0, which are 100198, 100196 and 100197 ; the week drawn has its absence
on Wednesday and Thursday from 9:00 to 11:30, the `[540,2],[690,1]` of
100336 and 100337.

The diagnostics attached with them came from 2026.12.4, not from the build
made for this : its manifest says so and the three levels carry their old
names. So nothing here was written to that hardware yet.

Restarted on the build (`2000.1.1b284`, second dump of the same evening),
the rooms carry the flags as read : the four options and the lifestyle
program available, presence detection not. The reporter then changed the
levels from Home Assistant and reports that it works. Their screenshot
shows absence at 15.0 and night at 16.5, where the dump read 15.5 and 17,
and the room's own setpoint at 16.5 after the 23:15 night slot -- the
radiator following the new level, since that setpoint is read from the
cloud and never computed here. The dump itself predates those writes :
its journal is empty and the three levels still carry October's dates.
So the write is the reporter's word and one screenshot, not a dump read
back ; the switches were not reported on.

### Left alone

Nothing reports the level a room is on ; it could only be computed from the
week and the clock. `open_window_state` (104051) is on none of these rooms.

Not checked on hardware : only the Navizone can be, and its rooms carry
anticipation alone, as before.

### What the reporter's app shows (issue #291)

The same account, this time a whole dump with screenshots of the Android
app beside it (2026-12-11). The Options tab of a room lists four switches
and no other : open window detection (on), unexpected events, heating
anticipation and adaptive planning (off) -- the four the bits above give
(100024 at 47, 217 at 3103), reading what 104050, 100103, 100450 and 100102
read. No presence detection, no energy saving, no powerful mode. The program
screen draws Wednesday as presence from 06:30, absence from 09:00, presence
from 11:30 and night from 23:00, which is 100336's
`[[390,1],[540,2],[690,1],[1380,3]]`, and gives presence 19.0, absence 15.5
and night 17.0, the three levels. So the reading of the app's code holds on
a device for what it shows ; a write is still unseen.

That dump is not a test of the build the issue names. The reporter wrote
of trying 2000.1.1b284 ; the dump reads 2026.12.4 for the manifest and for
the loaded integration, the rooms still mapped with `presence_mode`
(100506) and the three levels as strings. Either the beta was not
installed, or Home Assistant was not restarted after it : the dump does
not say which. The fixture
`divali_neo` is now made from it by `fixture_from_dump.py` ; the values are
those of the hand-cleaned one but the two temperatures.

### The reading has a module of its own (issue #285)

`model.py` says what a device is, family by family ; a room is the one
device that then says what it has, bit by bit, and that reading had grown
into the middle of `apply_capabilities` with its eight constants. It is
`magellan/room.py` now : the masks, the one-bit options as a table (flag,
mask, bit), the rules that are more than one bit beside it, and
`ROOM_OPTIONS`, which `capability.py` used to hold. `model.py` calls
`apply_room` for a room and nothing else.

A move, not a change : neither snapshot moved (2026-12-11). pyright
covers the new file.

The masks' members are named, an `IntFlag` per mask, with the labels the
capability table already gave them, not the catalogue's own words ; and
`OVERRIDES`, nineteen bare ids until then, names each model in a comment
and says once what a group of them corrects. The table compares equal to
the one it replaces.

One thing the enums changed without meaning to, caught in review : an
`IntFlag`'s complement stops at the members it names, so `~ELECTRIC_HEATERS`
was 15 and a room reporting a generator past the catalogue's last (512)
read as a heater. `heated_only` complements the plain integer again, and a
test holds it. No dump reports such a value.

Those enums are also where the capability table's labels for 217, 100023,
100024 and 103026 come from (`bits_of`) : the members were listed twice,
once to show a mask and once to read it, under two sets of names. The
labels are the member names lower-cased, so the three tables compare equal
to the tuples they replace and no state string moves.

### A mask's members are written once (issue #288)

The same had happened to the tank's mode list, `supported_dhw_modes`
(105011) : its members were in `capability_table.py` as labels and in
`const.py` as the modes a tank is offered, and the two disagreed on bit 4,
`auto` on the sensor and `eco_plus` on the select. Neither is wrong. The
catalogue names the member `Automatic`, and the value it stands for on 87
`AutomaticSetpoint` (3) ; `eco_plus` is the option this integration has
always shown for 87 at 3, the name automations and translations hold. So
the member is `DhwMode.AUTO`, the label stays `auto`, and `DHW_MODE_MASKS`
says in one place that the automatic mode is the option `eco_plus`.
Renaming either would move a state string for no reading it corrects.

The enums are in `magellan/masks.py`, the room's three and `DhwMode`, with
`bits_of` and nothing else : `room.py` keeps the rules that read a room's
masks, `tank.py` the table that reads the tank's (out of `const.py`, which
scripts load on its own and so imports nothing), and the capability table
labels 105011 and `available_dhw_modes` (168) from the same members. They
were first left where they were read, a tank's mask labelled by a function
of the room module ; the maintainer asked for one place (2026-12-12). Three
rules in `tests/test_repo_rules.py` hold the rest : an `IntFlag` is defined
once and no two list the same members ; a literal tuple of labelled bits
whose bits and labels are an enum's is refused (labels too since #207,
where two masks share four bits) ; and no code reads a bit as
`& <integer>`. The one such read left, the write member of the catalogue's
`accessType` in `diagnostics.py`, has a name. A named constant written
beside an enum is not caught.

The table's other masks stay literal tuples, and move to an enum when
they are touched for another reason.

### The modes and speeds have theirs too

What was left in `apply_capabilities` after the room was the same kind of
reading for another subject : `supported_system_operating_modes` (100022)
narrowing the modes, `available_fan_speeds` (100800) and
`air_circulation_supported_speeds` (350) picking a set of speeds. It is
`magellan/air.py` (2026-12-12, on the maintainer's word), with
`narrowed_modes` and `HVAC_MODE_MASKS` out of `const.py` ;
`apply_capabilities` is the guard for a device not yet polled, the water
circuit, then `apply_room` and `apply_air`, in the order they ran before.
`model.py` is back to what a device is.

`HVAC_MODE_BITS` goes to `masks.py` as the literal it was : its `auto` is
6, two bits at once, and an enum iterates single bits only, so `bits_of`
would lose it. A move alone ; neither snapshot changed.

### The Alfea Extensa overrides came down (issue #287)

Three of the nineteen entries of `OVERRIDES` were for heat pumps the
vendor's app drives over Overkiz alone, `productId` 2 :

| Model | Name in the catalogue | Where the `productId` is read |
| ----- | --------------------- | ----------------------------- |
| 76 | Alfea Extensa Duo AI | the catalogue |
| 219 | Alfea Extensa Duo A.I. 3 R32 Thermor | the catalogue |
| 211 | Alfea Extensa Duo A.I. 3 R32 | four payloads of one account, gduteil/cozytouch#12 (2024-06-25 to 09-29) ; the catalogue says 0 |

They were written when the Magellan copy was the only thing this project
showed of such a machine. It is not any more : the picker does not offer a
PassAPC device, and one added earlier is removed once Overkiz shows the
account's devices (*The Overkiz devices show as entities*). So the entries
only acted on what is left in between, an old Magellan device on an account
whose Overkiz session is refused, which every write already fails on. The
maintainer's call (2026-12-12) : they go, and 211's `productId` is recorded
in `LEARNED_FROM_DUMPS`, which is what keeps it a heat pump.

What that device reads now, and read before :

- **76** : its two zones keep their climates on the zone modes (7, 8), off
  and heat. Zone 1 reads its temperature (117) where the override hid it ;
  the exhaust temperature (116) shows ; the heating mode is no longer
  pinned to manual.
- **211 and 219** : the climates were read off capabilities 1 and 2 with
  off, heat and auto. They are now read off 7 and 8 with off and heat, as
  every other heat pump, so the two entities are new ones and the old pair
  is gone. The exhaust temperature (116) shows, and the heating mode is no
  longer pinned to manual. Whether 7 and 8 carry a mode on that machine is
  not known : the catalogue names 8 a power on some products (*Id 8 is
  deliberately not here*), and no capture of 211 is in this repository.

That second point is a loss on the fallback device, taken knowingly : it is
a mirror nothing can write to, and it leaves as soon as the Overkiz read
holds. Nobody has reported being in that state.

The snapshots moved for 76, 211 and 219 and nothing else. `OVERRIDES` is
sixteen ids.

Left, for lack of a dump : Naema 2 30 (227), Loria 3 Duo R32 (418), the
Calypso Split (664, 754) and the Egeo (957, 1010). The Naema 3 (1444-1448)
stay for another reason : 1444 and 1447 report `productId` 4, not a PassAPC
product, and learning it would retype them from gas boiler to thermostat.

### model.py reads from the top (issue #295)

After #286 the file only said what a device is, and still had to be read
from the bottom : `get_model_infos`, which is the order everything is
applied in, came last, after 550 lines of tables. Four moves, no answer
changed :

- The module's docstring is that order, and the sections follow it : the
  entry points, what the API's classification says, what the device
  reports.
- The list of flags it used to carry, with two missing, is gone ;
  `ModelInfos` in `infos.py` already declares each one, and now says beside
  it what its absence reads as.
- `derive` did three things and composed a label only to cut it again on
  `" (#"`. `kind_of` answers type, modes and flags, `name_of` the name, and
  `derive` applies both.
- `OVERRIDES` and `MODEL_NAMES` are data per model id and live in
  `model_overrides.py`, as the catalogue and the product ids have their
  file. For that file to stand below `model.py`, `CozytouchDeviceType`
  moved to `infos.py` (which named it as a string to dodge the cycle), and
  the mode tables both sides share went where their reading already is :
  `OFF_HEAT`, `OFF_ONLY` and the two room tables to `air.py`,
  `MANUAL_ECO_PROG` to `tank.py`. `model.py` still names them all, so no
  import elsewhere changed. `MANUAL_ONLY` is deleted as dead code : #287
  removed the Alfea overrides that were its only readers and left it.

Neither snapshot moved (2026-12-12). pyright covers the new file.

Left for its own pull request : one table per product type, in place of
`PRODUCT_TYPES`, `DERIVED_TYPES`, `DERIVED_FLAGS`, `SLOT_LABELS` and the
two winkable sets.

### One row per product type (issue #295, the last point)

What a `NAVI_HUB` is took five tables to read : `PRODUCT_TYPES` for its
ids, `DERIVED_TYPES` for its type and modes, `DERIVED_FLAGS`, `SLOT_LABELS`
and the two winkable sets. They are one table now, `PRODUCTS`, a row per
product type : ids, type, modes, flags, the word and base of a device named
after its position, whether it winks and whether a zone behind it does.

A row with no type is a product that decides nothing, and the family the
device declares answers : `REMOTE_CONTROL`, as before, and `ROOM`, which
`ROOM_BEHIND` types by the interface it hangs off. `DERIVED_FLAGS` had a
`ROOM` entry nothing read, a room's flags being `ROOM_ANYWHERE`'s ; it is
not carried over.

The same answers : neither snapshot moved (2026-12-12).

## Two bits no source names : 311 bit 32 and 100002 bit 64 (issue #209)

Both show as `unknown (N)`, which is what an unnamed bit is for. This is
where the search stands, so the next reader of a dump does not repeat it.
Corpus of 2026-11-10 : 9958 readings, 60 model ids, 385 capability ids.

**`dhw_smart_grid_request_capabilities` (311), bit 32.** Two tanks read
33 : 1642 (TD 270 VS ATE 1200M TYB V5S) and 1669 (THE CV5 AEROMAX PREMIUM
WH 100L NP). Others read 1 (1368, 1369, 1371, 1376) or 30 (236, 390,
1365). The catalogue's `DHW_SmartGridRequestCapabilities` stops at 16. The
Android app (3.34.0) has no member for 311 and never uses the number ;
the iOS app (3.34.0) names no smart-grid capability. The apps' only
smart-grid notion is bit 8192 of the hot-water masks, which is not 311 :
no client reads it, the bit comes from firmware.

What the two tanks share against the seven others : the V5 generation,
standalone on their own Wi-Fi (219, 88, 98, 121, 381 of their own),
308 and 309 reported and 313 not, every smart-grid reading idle, firmware
2.5.3 and 2.7.3. Two tanks are a correlation, not a meaning. What would
settle it : a dump of a V5 tank before and after enabling the app's
Flexibility offer or wiring its smart-grid input.

**`ventilation_options_supported` (100002), bit 64.** 111 on 557-561 and
1734-1737 ; 11 on 1382, 1577, 1588, 1837, 1862. The catalogue's
`ROOM_stEstimationsCapabilities` names 1, 2, 4 and 32, and 8 and 16 as
Reserved ; the Android app names 1, 2, 4 and 32. 64 is in neither. Its
dynamic twin, 100024, never sets it (0, 1, 9, 11).

Bit 8 is set on every 11 and 111 reading. It is now `reserved` in
`Estimation`, the catalogue's word, so a known bit is not counted as
unknown ; what it does is no better known than 64's. Nothing reads it.

Neither row changes otherwise. Look again when the app's capability enum
gains a member for 311, or when the catalogue's row for either id moves :
the `Catalogue` workflow opens an issue on that diff.

## A tank's heating range is a choice where it has one (issue #207)

`dhw_operating_mode` (230) says when a tank may heat : permanently (0),
inside the time ranges 245-251 (1), off-peak (2). On a tank whose hot-water
modes (105011) declare no prog, it is the only way the schedule is turned
on or off, and it was a disabled diagnostic here.

What the Android app does (3.34.0, members and values only) : it offers the
choice where `supported_dhw_system_operating_modes` (105012) declares bit 1
and bit 2, and none where it declares bit 1 alone ; it writes 230 from the
tank's main screen and its ranges screen, and writes only 0 and 1, never 2.
The Lineo 1959 (2026-11-12) agrees : 105012 = 3, 230 = 0, and the app shows
the two choices with permanent heating selected, its ranges filled anyway.

The app presents it as when heating is allowed, not as a mode, and so do
the labels here : "Heating Allowed", always or during custom time slots.
Called a mode, it read as a second hot-water mode beside 87's (maintainer,
2026-12-14).

So 230 is a select, enabled and in the main section, wherever 105012
declares both (`apply_tank` in `tank.py`, read in `capability.py`) : 3, 7,
11 and 15 in the corpus. Its options are the two the app writes ; off-peak
is never offered, and reads as itself while a tank holds it, which no
capture shows. Where 105012 is 1 or absent, 230 stays the reading it was.
The masks of 105012 and 223 became `DhwHeatingRange`, which shares its four
bits with `dhw_panel_capabilities` (336) : the repository rule against a
mask listed twice now matches labels as well as bits.

The owner's test the issue asked for had been made already, on the tracker
this repository came from (#321) : a Lineo Connecté 120 L, 2026-10-18, 230
written 0 then 1 through `set_capability_value`. Both read back, and the
app showed each once closed and reopened. 2 was not tried, as the app never
writes it. The same owner had first chosen Prog in the mode select : the
app then showed neither Manual nor Eco+ and the tank did not heat in its
slots, which is the two things this entry keeps apart.

Limits. One heater, its owner's word, no dump after ; written with the
older integration's call, not through `Hub.write`, and not from this
select. The app
does something else for a tank of 100 L or less when it switches to the
time ranges, not read ; such a tank (1669 is one) gets the same select,
untested. An install that had enabled the diagnostic keeps that sensor in
its registry, unavailable, until it is deleted.

### A second tank, and what permanent heating does

An Explorer V5 270 L (1642), read and written by its owner on 2026-12-16
and 17, on the tracker this repository came from (its pull request 235, a
select of that integration's own) : `dhw_operating_mode` (230) = 1,
`dhw_system_operating_mode` (223) = 3,
`supported_dhw_system_operating_modes` (105012) = 15, and the app beside it
offers two choices, permanently and during the slots. 230 written 0 then 1 :
both read back within a poll, the value's modification time moving each
time.

- **Permanently allows heating, it does not force it.** Outside the slots,
  target 60 °C and the middle probe at 54.6 °C : nothing within 10 minutes ;
  target 55 °C, probe at 51.6 °C : nothing within 20. Drawn down to 14.9 °C,
  target 55 °C : `heating_status` (99) on at the first poll, under a
  minute, and off within 15 seconds of 230 going back to 1.
- **223 is narrower than 105012 there**, 3 against 15, and the app follows
  223. The rule here gives the same two options on that tank, since it
  never offers more than the two the app writes ; 223 is not read for it.
  A tank whose 223 lacks a bit 105012 has would get a choice the app does
  not show : none is in the corpus.
- **3 is self-consumption**, `Heat_SelfConsumption` in the catalogue's
  `DHWOperatingRange`, bit 8 of the two masks. It reads as itself like
  off-peak, and is no more offered ; no capture holds it.

Limits. One tank, its owner's account of it, no dump seen here ; written
from the other integration's select, not this one.

## A tank's time ranges are written

`prog_01` to `prog_07` (245-251, `DHW_TimeSlotSchedule<Day>`) say when a
tank may heat while `dhw_operating_mode` (230) reads 1. They were seven
sensors and nothing wrote them.

The evidence is two dumps of a Calypso Split 270 L (1369), 2027-01-02, around one edit in the Cozytouch app, with its
screens beside them. Saturday's second range went from 14:00-16:00 to
14:00-16:30 :

| id | before | after |
| -- | ------ | ----- |
| 250 | `[[0,390],[840,960],[0,0]]` | `[[0,390],[840,990],[0,0]]` |
| 230 | 0 | 1 |

No other day moved : the app writes the day that changed, alone. A range is
`[start, end]` in minutes past midnight, three a day, `[0,0]` for one not
used. An end at midnight is 1440, which a Duralis (1365) reports.

**What the tank declares is what is refused** : `max_schedule_ranges_per_day`
(244, 3), `min_schedule_ranges_per_day` (329, 1), `schedule_range_step` (330,
15 min), `schedule_range_max_duration` (331, 1440) and
`schedule_range_min_duration` (332, 15), and `heating_period_min_duration`
(307), the minutes a day has to add up to. 307 reads 480 on the three models
seen (390, 1365, 1369), and every day of every one of their dumps makes 480
or more, most of them exactly : 06:00 and 02:00, 10:00-18:00, 00:00-08:00.
What the app or the tank does with less was not seen. A tank that declares
no minimum is held to none.

**A program of its own, `hot_water_ranges`**, and not `hot_water` : that one
is the setpoint week at 237-243, which the Aqueo and the Duralis report
beside this one. It answers as `kind: periods`, so the card edits it as it
does a zone's comfort periods, in words of its own, and `set_schedule` takes
`periods`. The card checks the day's minimum when saving and not at each
edit : a day at the minimum goes under it while a range is being moved. It
checks every changed day before writing the first.

`followed` in `get_schedule` is 230 = 1. The app greys the ranges out while
heating is permanent ; here they stay editable and the card says they wait.

The calendar is read-only for the same minimum : an event deleted or
shortened alone would be refused most of the time. No Assist tool and no
device trigger cover these ranges.

The Calypso's owner tried the build 2000.1.1b352 (#352) and reports that it
works, 2027-01-02. That is their word, with no dump after, and it does not
say whether heating was permanent (230 = 0) when they wrote. The string is
the app's, checked on the test HA too. No other model has been tried.

## A heater chooses its boost where it declares both (issue #319)

A towel rail with a fan heater has two boosts : frame and fan, about 2 kW,
or frame alone, "drying", about 1 kW. `boost_mode` (104044) starts whichever
was used last, from here as from the app, whose Doris screen offers no
choice either. `boost_with_fan` (103114, `ROOM_FanActivationDuringBoost`,
`accessType` 7 in the catalogue) is the choice, and was a diagnostic
reading, off by default.

It was written once on hardware : a Sauter Marapi 2 1750 W (2418), by its
owner, with the row turned into a switch on 2026.10.1b1. 0 then a boost :
no fan. 1 then a boost : fan. Told by ear, standing by the rail ; the value
read back within a poll. A boost already running keeps its type.

The id alone decides nothing, because radiator rooms behind a hub report it
too and have no fan. `ventilation_controls_available` (100004) does :

| capture | 100004 | boost with fan (16) | without (32) | 103114 |
| ------- | ------ | ------------------- | ------------ | ------ |
| Doris 2000 W (1577) | 49 | yes | yes | 0 |
| Nefertiti 1500 W (1837, 1862) | 49 | yes | yes | 1 |
| Riva 5 (1560, #233) | 49 | yes | yes | 0 |
| Marapi 2 750 W (2416, #298) | 33 | no | yes | 0 |
| a Sauter towel rail's room (#237) | 17 | yes | no | 1 |
| a radiator's room (#237, #68) | 1 | no | no | 1 |

A device declaring both bits carries `boostTypes`, set in `air.py`, and its
103114 is a select. Every other device keeps the reading it had : one boost
is nothing to choose between. The mask is `AirControl` in `masks.py`, which
the two rows' labels are now derived from.

A select and not a switch. It was a switch first, named after the row,
"Boost with fan", and beside `boost_mode` it read as a second boost to
start, when it starts nothing : the maintainer asked what the difference
was (2026-12-15). The app has two functions for the two boosts, "Boost" and
"Dry mode" (Android 3.35.0, the native screens' strings : "How much time
would you like to spend in Dry mode?"), so the select is "Boost type" with
those two options, 1 the boost, 0 drying. `boost_mode` still starts it.

Limits. That the app's "Dry mode" is the boost without the fan is the
report's reading, where its owner calls it "drying" ; no call site ties the
string to 103114. One device written, and not one of those in the table : no dump of
the 2418 was seen, so that it reads 49 is assumed from the Doris of the
same report. The Riva 5 is a radiator, and what its two boosts are is
unknown ; it gets the switch because it declares them. The boost's end time
read back was thirty minutes for both types on the Marapi, against the
fifteen `boost_with_fan_duration` (103119) gives : durations are left
alone. Not checked on the Navizone, which reports none of these.

## Rows named after a boiler, renamed

The table began as one boiler's capture, and a dozen rows kept that
boiler's words on devices that are none. Raised by gduteil/cozytouch#231,
about a Thermor Aérolia V6 R32 Duo (1699, `productId` 54, generator 1391)
whose dump was not seen here : an exhaust temperature on a machine with no
flue, and two meters both called `power_consumption`. A walk of the twenty family
fixtures, every device resolved against the table, found the rest : two
ids under one name on one device, or a name that says another device.

| id  | Catalogue                           | Was                         | Is                                | Where        |
| --- | ----------------------------------- | --------------------------- | --------------------------------- | ------------ |
| 44  | `HOME_GazHeatConsumptionCumulated`  | `ch_power_consumption`      | `gas_heating_consumption`         | everywhere   |
| 45  | `HOME_GazDHWConsumptionCumulated`   | `dhw_power_consumption`     | `gas_dhw_consumption`             | everywhere   |
| 46  | `HOME_GazTotalConsumptionCumulated` | `total_power_consumption`   | `gas_total_consumption`           | everywhere   |
| 57  | `HOME_ElecHeatConsumptionCumulated` | `power_consumption`         | `heating_electricity_consumption` | everywhere   |
| 59  | `HOME_ElecDHWConsumptionCumulated`  | `power_consumption`         | `dhw_electricity_consumption`     | everywhere   |
| 94  | `SerialNumber_DEVICE_1`             | `product_number`            | `device_serial_number`            | everywhere   |
| 98  | `SerialNumber_MAIN`                 | `product_number`            | `main_serial_number`              | everywhere   |
| 109 | `GENERATOR_WaterOut1`               | `boiler_water_temperature`  | `flow_water_temperature`          | everywhere   |
| 110 | `GENERATOR_WaterOut2`               | `boiler_water_temperature_z2` | `flow_water_temperature_z2`     | everywhere   |
| 116 | `GENRATOR_WaterReturn`              | `exhaust_temperature`       | `return_water_temperature`        | `HEAT_PUMP`  |
| 117 | `ROOM1_AmbientRoom`                 | `thermostat_temperature_z1` | `room_temperature`                | `ONE_ROOM`   |
| 158 | `ROOM1_OverrideSetpointDuration`    | `override_total_time_z1`    | `override_total_time`             | `ONE_ROOM`   |
| 159 | `ROOM1_OverrideSetpointRemaining`   | `override_remain_time_z1`   | `override_remain_time`            | `ONE_ROOM`   |

**The shared row moves where the catalogue's meaning is one for every
device.** 57 and 59 are the electricity for heating and for hot water,
whoever reports them : the Calypso Split's interface (1353) showed two
"Power consumption" as the heat pump did. 44 to 46 are the gas meters and
did not say so : the Hybrellia (2145) reports 44, 45, 57 and 59 together,
which is why the Aérolia's pull request's `dhw_power_consumption` for 59
was not taken, 45 holding that name. 94 and 98 are two serial numbers, both
on the Naema 3 Micro (1444) ; 335 keeps `serial_number`. 109 is the flow
water of a generator, a boiler's included, and a water circuit's own
(`Water circuit`, typed `THERMOSTAT` like a boiler's thermostat, so no
`per_type` could have told them apart). 110 is the same water for the
second zone and follows it, though no fixture reports it.

**116 is renamed on `HEAT_PUMP` alone**, which covers the heat pump
(`productId` 54) and its generator (58-61), where it is reported. A boiler
keeps `exhaust_temperature` and its `exhaustTemperatureAvailable` flag :
the catalogue says return water there too, but the Naema fixtures read 116
equal to 109, idle, and no boiler's owner has said which it is.

**`ONE_ROOM`** is a towel rail, a radiator, a room behind a gateway and an
air conditioner : one room, so no `_z1` to tell from a `_z2`, and what 117
measures is the room, not a thermostat. 158 and 159 already dropped the
suffix on the two heaters. A boiler, a heat pump and the room behind an
Alfea keep the zone names.

What the Aérolia's pull request says it read, heating idle : 116 at 18.9
°C under 109 at 20.08, 57 at 145 kWh, 59 at 12.3. What the fixtures here
read, generator by generator :

| Generator                    | 109 flow | 116 return |
| ---------------------------- | -------- | ---------- |
| Alfea Extensa S Duo (2327)   | 34.86    | 32.39      |
| Alfea Excellia S (1391)      | 23.07    | 23.22      |
| Hybrellia (2146)             | 31.20    | 35.01      |

One fits a return under its flow, one is idle, and the Hybrellia's return
is above its flow, which the name does not explain : a boiler beside the
heat pump, or a capture taken as it stopped. The names are the catalogue's,
not a measurement's.

Limits. The Aérolia's dump was not seen, only the readings its pull request
gives. The walk sees the devices of the fixtures and no other. Nothing was
checked on hardware but the Navizone's rooms, which report 117, 158 and
159. An existing install keeps its entities and their ids, the unique id
being the capability's ; the displayed name changes, in every language.

### Left alone

192 and 193, the two points of the heating curve, which the same pull
request turns into numbers on the catalogue's `accessType` 7, with bounds
of its own. That is not a control (see *`accessType` answers a different
question*) : they stay readings until an app screen shows the setting.

25, 26, 28 and 29 : the catalogue speaks of an electrical heater's starts
and running time where the table says CH and DHW pump. All four read 0 on
the Aérolia, which separates nothing.

118, 117's second zone, and 117 itself on a boiler or a heat pump :
whether those are a thermostat's reading or a room's, no report says.

## Frost protection is a preset on a heater that states it

A room's electric heater reports `antifrost_temperature` (103199, 7 degrees)
under the range its setpoint is adjusted in (160/161, 12 to 28), so no stepper
reaches it. The app holds it by writing 40 at that value. `frost_protection`
does the same, programme and override off first, and a manual setpoint equal to
103199 reads back as the preset. 103199 alone gates it, as for the reading
(*The third one, not taken*) ; cooling devices are left out.

Leaving the preset by hand writes back the last manual setpoint, kept across
restarts in the entity's restore data. The programme's setpoints are not
remembered. With nothing remembered, no setpoint is written : the device stays
at 103199, so the preset reads frost protection again until a temperature is
chosen. The lowest of the range was written there until 2027.1.6, a setpoint
nobody had asked for (review on hacs/default#17833).

Tried on one radiator room behind a CozyBox : entering, leaving for basic and
for prog, the latter's setpoint showing about 80 seconds later ; then basic
again after prog and frost protection, and after a restart, both giving back
the manual setpoint.

`boost_mode` (104044) is not written by the preset. Tried once, for a few
minutes : with boost on, choosing frost protection left boost on in HA and in
the app, and the setpoint at 7. HA showed `heating` while the radiator was not
heating. Boost is the room's own switch, so it is left to it.
