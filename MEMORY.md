# Project memory

What past sessions settled, so the next one does not redo it. Each line is a
conclusion with where its evidence lives. Newest correction wins ; when you
overturn one, edit the line here in the same pull request.

## Settled — do not re-probe

- **The capability catalogue exists.** `GET /magellan/productmodels/capabilities`
  returns 405 ids with name, enum, unit, bounds and `accessType`, readable with
  an ordinary account token. `scripts/capability_catalogue.jsonl` is the last
  read. Atlantic's `name` is an internal id, not a translation key : check a
  row's meaning against it, never rename an entity to match it.
- **The model catalogue exists.** `GET /magellan/productmodels/models/{modelId}`
  answers for any model id, owned or not. Query it before asking a reporter
  what a device is called.
- **No second data plane.** `setupviewv2` is the whole functional payload,
  but for consumption : `GET /magellan/setups/<setupId>/consumptions?periodicity=daily`,
  implemented from `mmnlfrrr/cozytouch`'s ACI HYB capture ; first seen
  answering on #190's CozyBox (164 = 2, one series, mode 0). Capability 164
  gates it : the Navizone reads 0 and is never asked, the fork's Duralis
  1040. Behind a hub a series is a room's, named by `zoneId` (#291, two
  rooms ; #237, eight ; #190, one) : the room's device gets its own energy
  and cost, the setup's stay their sum. `docs/decisions.md`, *Consumption*.
- **Each finished day goes to the statistics on its own date** (#345) :
  `account/history.py`, per use (`category` 1 heating, 2 hot water) and per
  room, ids on the setup's id, filed at local noon. The statistics are the
  only copy of the days. Seen on the test HA, on no real account yet.
  `docs/decisions.md`, *The past days go to the statistics*.
- **The Overkiz plane is empty for the Navizone account.** The token mints
  an Overkiz JWT, but `enduserAPI/login` answers 401 there ; it answers 200
  where a device is on Overkiz (below). `docs/api-surface.md`.
- **`productId` classifies a device, not `modelId`** -- the vendor app resolves
  on the pair (own `productId`, parent's `productId`). `docs/decisions.md`.
- **100022 is the firmware family's mode mask, not the device's** ; 166 narrows
  it but moves with the season, so it picks modes, never a device type.
- **102020 is the system's service** and propagates to every room ; 7 is the
  room's own state. Settled by capturing the iOS app. `docs/decisions.md`.
- **The general stop is 102020 at 0**, and every room follows : 7 and 181 to
  0, 166 to 1. Read off a dump taken after the app's stop (2026-09-28) ; what
  starting again does to the rooms is unseen. `docs/decisions.md`.
- **Air circulation is household-wide, but the app shows it per room**, so the
  per-room entities are correct. Do not move them onto the gateway.
- **The Android dex is spent** for naming : it names 188 ids, all but five
  already mapped. Its write call sites are the only writability signal
  (`docs/decisions.md`).
- **A programmed absence is 2** : the app writes 152 = 2 for a start still to
  come, and the rooms' 100261 follow at 2. 2026-09-28 dump, Navizone.
- **The setup PUT is what sets an absence** ; the Navizone refuses the
  152/222 mirror writes (403, state 4) and still turns programmed.
  2026-10-05 HA history, `docs/decisions.md`.
- **153 stays 0 on a split's room**, cooling (Navizone) or heating (#224
  Murao), so it is no running signal there and a room naming only a split
  no longer reads it. **100024 without bit 1 hides 117** in the app, which
  #224's rooms read at 0. `docs/decisions.md`.
- **A room's eco mode is bit 256 of 217**, not of 100023 : #246's Takao
  rooms carry it and show the switch, #224's Murao carry it in 100023 only
  and show none, the Navizone in neither. Read in the Android app's options
  list (3.35.0) ; 100507 is the state and the write. `docs/decisions.md`.
- **104044 is a heater's boost, never a split's** : a room naming a split
  and no electric heater (103026) gets no `boost_mode` ; its own is the
  powerful mode, as #246's Options tab shows. `docs/decisions.md`.
- **A room has schedule anticipation (100450) when 217 carries bit 8** :
  only the Navizone rooms do, and read 1 ; Takao, Murao and #237's
  radiators lack it and read 0. Maintainer's call on the masks, no app
  screen seen (2026-12-11). `docs/decisions.md`.
- **Absence timestamps are plain unix time** ; 315 is not
  added. 2026-09-25 dump, `docs/decisions.md`.
- **A model the catalogue drops keeps its name** and its productId, listed in
  `DROPPED_FROM_CATALOGUE` ; the sync test subtracts it. Maintainer's call
  on #198 (180 ids, 2026-11-10). `docs/decisions.md`.
- **103114 chooses a heater's boost where 100004 carries bits 16 and 32** :
  a select there, "Boost type", boost (1) or drying (0), the app's two
  names (Doris 1577, Nefertiti, Riva 5 read 49), a reading elsewhere
  (Marapi 2416 reads 33, radiator rooms 1). Not a switch : beside
  `boost_mode` it read as a second boost (maintainer, 2026-12-15). Written once, on a
  Marapi 2 1750 W (2418), told by ear (#319). `docs/decisions.md`, *A
  heater chooses its boost where it declares both*.
- **103026 says whether a room is a heater** : 128 on the Taluha radiators
  (gduteil#172), 16 on an OROSI 2 (#190), 8 on every split (#61, Navizone),
  absent on 2024 Takao. A room naming only electric heaters loses the air
  conditioner's modes and controls, powerful mode included ; its boost is
  104044. `docs/decisions.md`.
- **The CozyBox drives air conditioners too** (Murao, Takao), so a room's
  gateway never says what is in it ; and 100004 is no swing signal, since
  Takao rooms read 9 and swing. `docs/decisions.md`, *issue #190*.
- **105011 is the tank's mode list**, as the app reads it : the Lineo 1959
  reads 7941 (no prog) and the app greys PROG out. 230 is its "Chauffe
  autorisée" choice, 0 permanently, 1 during the slots (245-251) ; 105012
  reads 3 there. 2026-11-12, app beside a dump. `docs/decisions.md`, *The
  hot-water modes come from 105011*.
- **230 is a select where 105012 declares bits 1 and 2** (#207) : options
  0 permanent and 1 the time ranges, the two the app writes (Android
  3.34.0) ; 2 off-peak is shown, never offered. One owner wrote 0 then 1
  on a Lineo 120 L (2026-10-18, the older integration's call) : both read
  back and showed in the app (#321) ; an Explorer V5 270 L (1642) took
  both too (2026-12-16) : permanent allows heating, never forces it, and
  3 is self-consumption, read, never offered. `docs/decisions.md`, *A
  tank's heating range is a choice*.
- **245-251 are `[start, end]` in minutes, three a day**, `[0,0]` unused,
  midnight as an end 1440 : a Calypso's (1369) dumps around one edit in the
  app, which writes the changed day alone (2027-01-02). 307 is the day's
  minimum total, 480 on the three models seen. Written as the program
  `hot_water_ranges`, apart from 237-243's `hot_water`. The Calypso's
  owner tried it and it works (#352, 2027-01-02, their word, no dump
  after). `docs/decisions.md`, *A tank's time ranges are written*.
- **A tank can hold a mode 105011 does not declare** : #298's 1376 behind
  an Alfea Extensa S Duo (2303, Magellan) reads 87 = 2 with 105011 = 32001,
  manual alone. The mode held at start is offered ; its current temperature
  is 111 where there is no 265. One dump, no app screen (2026-12-12).
  `docs/decisions.md`, *A tank shows the mode it is in*.
- **105906/105907 are a charge in %**, the setpoint restated (catalogue),
  read-only and off : the Lineo 1959 reads 75, its app shows no V40.
  `docs/decisions.md`, *The V40 setpoints are read-only percentages*.
- **Every heating circuit (TESC) is a device**, room-driven or not : 109 is
  its own water temperature, on no room ; on a room-driven circuit 19 is the
  flow setpoint the heat pump computes, 0 when nothing is asked (#219,
  gduteil c88). 106000 is a count of rooms (`TESC_RoomPresent`) and decides
  nothing. The circuit is `Water circuit`, the room behind an Alfea keeps
  `Heating circuit`. `docs/decisions.md`.
- **101-104 are a week of comfort periods**, JSON, three a day, gated by
  176/189/190/191 ; inside a period is comfort, outside eco (#229, #236,
  Alfea model 73). **On the Alfea they are a mirror** : the app writes the
  program over Overkiz (`setTimeProgramById` on the `deviceURL`, the week in
  103's own shape), Android 3.35.0, 2026-12-03. Every Magellan write to
  that device fails (103 state 4, 86 and 184 never complete), available or
  not. Read-only by the maintainer's call : no Overkiz plane here.
  `docs/decisions.md`, *The Alfea's program is a week of comfort periods*.
- **The Alfea Extensa overrides are gone** (76, 211, 219 ; #287,
  2026-12-12) : `productId` 2, Overkiz drives them. 211 is learned as 2
  from gduteil/cozytouch#12's payloads. The leftover Magellan device of a
  211 or 219 now reads its zones off 7 and 8, unverified. Naema 3 report
  4, not PassAPC : their overrides stay. `docs/decisions.md`, *The Alfea
  Extensa overrides came down*.
- **Rows named after a boiler were renamed** (gduteil/cozytouch#231, an
  Aérolia V6 1699, dump unseen ; then a walk of the fixtures) : 57 and 59
  are the electricity for heating and hot water, 44-46 the gas meters, 94
  and 98 two serial numbers, 109 and 110 the flow water, everywhere ; 116 the
  return water on `HEAT_PUMP` alone ; 117, 158 and 159 lose thermostat and
  `_z1` on `ONE_ROOM`. 192/193 stay readings : `accessType` alone.
  `docs/decisions.md`, *Rows named after a boiler, renamed*.
- **Atlantic named eleven hot-water ids once**, on gduteil/cozytouch#129
  (234-288). Check that list before reverse-engineering an id in that range.
- **The app retries each write once** and stops a sequence past that
  (`IDerogationFeature`, `.retry(1)`), with 60 s HTTP timeouts and 60
  execution polls 2 s apart. Android 3.35.0, 2026-12-04, room override.
  Its Kotlin override order (158, 157, setpoint) differs from the dump's ;
  the room screens are Flutter. `docs/decisions.md`.
- **A room's options are the app's, bit by bit** (Android 3.35.0,
  `GacomaTransverseRoom`, 2026-12-11, gduteil#228) : open window 100024
  bit 2, adaptive planning 100024 bit 32, unexpected events 217 bit 16,
  anticipation 217 bit 8, eco 217 bit 256, presence detection 100024 bit 4
  *without* 217 bit 16. Per room, never per hub. This overturns #273's
  presence rule : #237's radiators lose the switch and the `activity`
  preset. #291's app shows the Divali Neo's four options and no other, as
  the bits say. `docs/decisions.md`, *A room's options and lifestyle
  setpoints*.
- **Read a dump's version before the issue's** : #291 says 2000.1.1b284
  was tried, its dump reads 2026.12.4 throughout, with 2026.12.4's mapping.
  Not installed or not restarted, unknown ; not a test of the beta.
- **A lifestyle level is `[temperature, off]`, written `[20.5,"0"]`** :
  100198 presence (week state 1), 100196 absence (2), 100197 night (3) ;
  half degrees within 160-161, absence at most 19 and presence less one.
  Numbers where 217 and 100023 carry bit 4. #291's app screens (Divali
  Neo, 2026-12-11) show the three levels and the four options as read ;
  absence and night written from HA there, the room's setpoint following
  (reporter's word and a screenshot, no dump after ; switches untried).
- **A mask's members are written once** : an `IntFlag` in
  `magellan/masks.py` (read in `room.py`, `tank.py`, `air.py`, shown by
  `capability_table.py` ; `model.py` only types a device), its labels
  through `bits_of`, held by three
  rules in `tests/test_repo_rules.py` (#288). 105011's bit 4 is `auto`, the
  catalogue's name, and the option it offers is `eco_plus` : both stay.
- **A slot is three wide on 100320 and 100327**, two on 196 and 203 : a slot
  of the wrong width is refused. `docs/decisions.md`, *Issue #233*.
- **A lifestyle program is a week of occupancy states** : 100334-100339 and
  100341 (never 100340), ten `[minutes, state]` pairs ; 1 presence, 2
  absence, 3 night, drawn at the setpoints 100198, 100196 and 100197, each
  `[temperature, offState]`. Limits read from 306, 295 and 296 (8 slots, 15
  min step, 60 min apart there), the app's constants where undeclared.
  Android 3.35.0, 2026-12-11 ; on #278's room (557 behind a CozyBox) two
  days written from the card ended Done and showed in the app (dump of
  2000.1.1b278). #237's Sauter radiator rooms and #68's rooms beside the
  Calypso hold the same week (217 bit 4 on all, on no split room) and got
  the calendar too, unwritten. A program is one of three classes in `program.py`
  (`held_program`). `docs/decisions.md`, *A week of occupancy states*.

- **Readable but never writable : suspect Overkiz first.** A device the app
  drives over Overkiz still shows in `setupviewv2`, its values mirrored, and
  refuses every write (state 4, or never completing) whatever `isAvailable`
  says : the Alfea, #229 and #236. Ask whether the official `overkiz`
  integration sees it as soon as a dump shows writes refused, and make that
  control read-only rather than probe further.
- **`productId` 1, 2 and 3 are driven over Overkiz alone** (PassAPC boiler,
  heat pump, hybrid) : the app builds no Magellan device for them and does
  not poll their copy. Android 3.35.0, 2026-12-10 ; #252's Naema is 1,
  #229's Alfea 2. `docs/decisions.md`, *The app drives the PassAPC products
  over Overkiz alone*.
- **Overkiz is reopened, reading first** (maintainer, 2026-12-10, undoing
  the 2026-12-03 refusal) : a dump of a PassAPC account carries the Overkiz
  setup, and its Overkiz devices show as entities : a device per
  `HeatingSystem` (heat pump, zone), sensors by state name, `setup/devices` read once
  a session and daily, then `events/{id}/fetch` every 60 s, as the
  Magellan poll ; the interval is no option any more (a read a
  minute left the tester unavailable after ten, twice ; cause unproven). An account can list no
  Magellan device at all (Alfea Extensa behind a Cozytouch V2) : it is
  added without one. A PassAPC device added on the Magellan side is removed
  once Overkiz shows the account's devices, and the picker no longer
  offers one : one device, one protocol, no transition (maintainer,
  2026-12-10). `magellan/` and `overkiz/` import their own folder and
  `account/` (login, poll, consumption, tariffs ; 2026-12-14, #274), never each
  other ; the root, which Home Assistant loads, names all three (#263).
  `docs/decisions.md`, *The Overkiz devices show as entities*.
- **Overkiz writes follow the app ; setpoints, zone mode, heat pump mode
  and the weekly program are read back on hardware** (Alfea Extensa, dump
  of 2000.1.5b260, 2026-12-10) ; an absence completes but shows nowhere,
  a boiler's tank took on/off and boost (#252's Naema, 2026.12.4) and its
  one zone turned off stops the boiler itself, restarted by the boiler's
  mode select as in the app (tester's account, no dump after) ; zone
  control is unseen : a zone
  is switched on the side the heat pump is on (`set{Heating,Cooling}OnOffState`),
  its mode written after (`internalScheduling`, `comfort`, and `eco`,
  the one the app does not write on a heat pump : #337, the owner's
  ask, sent to no device), a setpoint goes
  to the override, comfort or eco by the mode and starts an override on a
  program ; the heat pump is `setPassAPCOperatingMode`. Android 3.35.0,
  read 2026-12-10, sent to no real device yet. Setpoints are numbers ; the
  tank is a third device (on/off, boost ; mode on a boiler ; a water heater
  entity over the same writes, order ours) ; an absence
  goes through `set_away_mode`, dates as `{year, month, day, hour, minute}`
  local, read back the same way, or through a switch and two date entities
  on the heat pump, as on the Magellan side ; the override's
  hours are kept in HA, its time left is minutes. The program is a calendar per zone and side, written whole by
  `setTimeProgramById` (number as a string, week as an array) through
  `set_schedule`'s `periods`. The dump keeps the writes (`overkizWrites`)
  and reads the setup in the coordinator's session. A zone control (never
  seen) gets the app's own sequences : auto switch before the mode, `manu`,
  `set{Heating,Cooling}TargetTemperature`, refreshes on the main component
  30 s later. No state says the heat pump runs :
  `core:HeatingPowerConsumption*State` are rated powers in kW.
  A failure is read from `history/executions` ; a refused session is
  retried hourly ; a 401 gets a login only for "Not authenticated".
  `docs/decisions.md`, *A zone and the heat pump are written as the app
  writes them*.
- **A series' `deviceUrl` is the Overkiz device's own** : on the first
  PassAPC account read (Alfea Extensa R32, Cozytouch V2, 2026-12-10) it is
  `io://…#1`, the heat pump's main component, for a device the setup view
  does not list. Magellan accounts' series are setup-wide, both ids null.
  The Overkiz login by JWT answers 200 there ; one address carries main
  component, zone, temperatures and three energy meters. A repair still
  points a marked device at the official integration ; controls stay
  writable. `docs/decisions.md`, *The Overkiz setup in the dump*.
- **A water heater of its own is on Overkiz too** : a Sauter Pagosa's
  account lists no Magellan device and logs in the same way
  (gduteil/cozytouch#210, one heater, 2026-11). Told by `io:DHWModeState`
  on a hot water device ; mode, setpoint (50-62, 55 in eco, none in auto),
  boost as days then a flag, sensors, a water heater entity. Absence,
  time slots and heating hours are read only ; nothing was sent to a
  heater. The `pagosa` family is its fixture. #333's Thermor Aéromax VMC 4
  (the V2 component, beside an Alfea on the same account) gets the same
  entities and adds `io:MiddleWaterTemperatureState`, a sensor of its own :
  53 where `core:TemperatureState` and the setpoint both read 50, one dump.
  The entity's current temperature stays `core:TemperatureState`. Its heat
  pump's and backup's powers are sensors in W, the official integration's
  unit, both 0 in the dump ; the fan's (18) is not shown : Android 3.35.0
  names none of these four states (read 2026-12-23), do not look there
  again. The
  `aeromax` family. `docs/decisions.md`, *A water heater on no heat pump*.
- **A mixed towel dryer on the boiler's water reads `core:WinterModeState`
  on** (#353, Riviera 2 M, over Overkiz, the `naema` family's), with
  `io:WinterModeSupportedState` true : the Android app's own test (3.35.0,
  2027-01-02). It leaves the boost alone there, so the climate entity does
  too. `core:OperatingModeState` `external` is manual, not that : two Asama
  with no water circuit read it. Modes and setpoint are written as the app
  writes them ; no command has reached a dryer yet. `docs/decisions.md`, *A
  towel dryer on central heating*.
- **The domain moves to `cozytouch_cloud`** : `cozytouch` is HA's own virtual
  integration (supported_by overkiz). The Marketplace refuses an update across
  a domain change and an uninstall while an entry exists, so a release in
  between (`move.py`, 2026.12) hands the entry over first ; 2027.1 finishes it
  (`migration.py`) and keeps the `cozytouch_` unique-id prefix and the old
  service names. `docs/decisions.md`, *A domain of its own*.

- **The repository is `cozytouch-cloud`** since 2027-01-01, `cozytouch-hacs`
  before : HACS refuses its own name in a default repository's
  (hacs/default#17831). Never create a `cozytouch-hacs` again, GitHub's
  redirect would go, and 2026.12's links with it. `docs/decisions.md`, *The
  repository is called cozytouch-cloud*.

- **1.4's entries are taken over too** (version 1, one per device) : each
  entry id becomes a subentry id, which keeps every unique id. The real 1.4
  on the test HA, 2027-01-01 ; no real account yet. `docs/decisions.md`,
  *gduteil/cozytouch 1.4 is taken over too*.

- **gduteil/cozytouch 2026.10.0's entries have this one's shape** (version
  2.5, subentries), so the 2027 take-over carries them ; run alongside, it
  owns `cozytouch.*` and `/cozytouch/` card URL, which Cozytouch Cloud
  leaves it while it has an enabled entry. Test HA, 2026-12-10.
  `docs/decisions.md`, *Beside gduteil/cozytouch*.

- **An unanswered request is an outage, not a session to rebuild** : a 5xx
  or a timeout keeps the token, waits 60/120/240/300 s, and holds the values
  ten minutes from the last read ; a 401 still logs in. The repair needs the
  status page to agree (#307, 2026-12-14 outage). `docs/decisions.md`, *An
  unanswered request keeps the session*.

- **The energy price is the setup's, at `/magellan/tariffs`** : the list
  keeps every tariff, `active` marks those in force ; mode 0 base, 1 peak,
  2 off-peak, price per kWh, slots as seconds since midnight (dump of
  2000.1.1b262, 2026-12-10). Written as the app does, create then enable
  on the setup's id, a plan posted whole ; numbers and a plan select on
  the installation's device, only where consumption answers. Prices and
  the plan switch written on a tester's account, 201 then 204 ; a
  replaced pair leaves the list (#262). `docs/decisions.md`, *The setup's tariffs
  are read and written*.

- **A dump masks serial numbers, SSID and Zigbee address in the values**
  (94, 98, 335, 219, 100044 ; #298). 88, the product reference, stays.

- **The licence is MIT**, the maintainer's call (2026-12-11), without
  asking gduteil : 1 744 of 19 500 Python lines were still theirs that day.
  The catalogue (hacs/default) wants an OSI licence and no ignored check.
  The review on hacs/default#17833 (2027-01-01) asked for permission or a
  rewrite ; the maintainer chose the rewrite : 1 333 inherited lines down to
  357, which are imports, imposed signatures, API names and labels. Do not
  reorder or rename those to move a blame. `docs/decisions.md`, *The
  inherited lines were rewritten*.

## Rejected — do not re-propose

- Turning the capability branches into a `SIMPLE_CAPABILITIES` dict (#86).
- An `OVERRIDES` entry typing LORIA 416-425 as a heat pump : deduced from the
  catalogue, not measured. Wait for a dump ; if it carries `modelFamily`, there
  is nothing to map.
- A "house" climate entity on the HUB carrying the system's modes, with the
  rooms cut down to off and the current mode : declined by the maintainer
  (2026-09-28), with five other shapes the same day. The answer, as the app
  draws it : a select per room for the system's service (102020, general
  stop included), and each room's climate reduced to off and the house's
  current mode (7). `docs/decisions.md`.

## Parked — each needs one specific piece of evidence

- 100004/100021 bits 1 and 2 : catalogue and Android app disagree on hygro vs
  temperature. Needs a unit reporting one without the other.
- Whether the cloud turns a programmed absence (152 = 2) to 1 at its start.
  The 2026-09-25 dump fits, but that absence was touched from Home Assistant
  first. Needs a dump taken after the start of one programmed from the app.
- **Families still missing from `scripts/test_ha/families/`** : the Lineo
  (1959), an
  OROSI behind a CozyBox (#190, dump pasted, not attached). Each needs one
  whole dump (setup, zones, every device) ; when a report brings one, add
  the family in the same pull request, without being asked (maintainer,
  2026-12-11) : `family-shots`, *Add a family*.
- **Accounts the app accepts and `/users/token` refuses**
  (gduteil/cozytouch#224, two water heaters on their own Wi-Fi) : the app
  (3.35.0) sends the same login but for its scope, `openid device_<unix
  seconds>`, and a Basic credential not read. The scope is on a tester's
  build ; needs one refused account's answer, and when it was created.
  `docs/decisions.md`, *The login carries the app's scope*.
- **311 bit 32 and 100002 bit 64 are named by no source** (catalogue,
  Android and iOS 3.34.0 ; #209). 100002's bit 8 is the catalogue's
  `reserved`. Needs a V5 tank's dump before and after the Flexibility offer.
  `docs/decisions.md`, *Two bits no source names*.
- A room slot (557-561) is a room index behind a gateway, not a product ; read
  the gateway's model via `masterDeviceId` before touching `model.py`.

## Working here

- Pull requests go to `mathieuletyrant/cozytouch-cloud`, base `main` ; the
  repository is no longer tied to `gduteil/cozytouch` or
  `mathieuletyrant/cozytouch`. A Claude Code on the web session opens them
  through the GitHub MCP tools, scoped to this repository. Its proxy
  refuses every native way to attach an image (GraphQL, Git Data writes,
  any pushed ref but a branch ; tested 2026-10-05, #179), so screenshots
  are pushed on a branch : `families.py publish --pr <n>` puts them on
  `family-shots/pr-<n>`, an orphan commit never merged and kept after the
  merge (the comment's images live on it ; maintainer, 2026-12-11), in
  one comment on <n> (`family-shots` skill). No second pull request : one
  was tried and found too much. uploads.sh is gone (maintainer,
  2026-12-11) : do not bring it back.
- **gduteil/cozytouch's captures are raw `setupviewv2`**, which
  `fixture_from_dump.py` reads as it does a dump : five families came from
  there (2026-12-15) : `naviclim` from its issue 54, `doris` 186,
  `hybrellia` 174, `naema_micro` 18 (the gas boiler over Magellan), `aqueo`
  129. The fixtures and `families.json` do not name that tracker
  (maintainer, 2026-12-15) : this line is where the source is kept. Twenty-three of its issues are copied under
  `gduteil/cozytouch/<n>/` on `issue-attachments` ; unused and whole :
  #137 Duralis Connect (1365), #13 Kelud (1382), #125 Alfea M (1941),
  #184 Excellia S Tri (1692), #9 a smaller Naviclim, #177 an Extensa S Duo
  with two circuits. A capture pasted in a comment is often hand-edited
  into invalid JSON : repair it in the scratchpad, never in the script.
  A 2024 capture carries ids the cloud no longer serves (nineteen on an
  Aqueo 390, 225 to 314, none in the catalogue) : prefer the latest.
- **Issue attachments are on the `issue-attachments` branch**, `<n>/`,
  copied by the `Issue attachments` workflow : the session proxy refuses
  github.com/user-attachments, Full network or not, and Crawl4ai refuses the
  dump as a download (2026-11-23, #224). Another public repository's are
  copied by a dispatch with `repo`, under `<owner>/<repo>/<n>/`.
- **A Magellan entity writes through `Hub.write`**, steps and a rule
  (stop, all, twice), never `set_capability_value` then a refresh ; a
  sequence with a decision in it is a function of `magellan/writes.py`.
  The absence's mirror writes are the exception, until it is reworked.
  `Hub` is the device's coordinator, not a gateway : to be renamed in its
  own pull request (maintainer, 2026-12-13). `docs/decisions.md`, *A
  write is its steps, carried out in one place*.
- `scripts/check.sh` runs ruff, pyright and pytest, CI's three checks ; run
  it before every push.
- **`scripts/test_ha/families.py compare` before every push that touches
  the integration** : twenty-one families photographed before and after, images
  in a comment on the pull request (`family-shots` skill). A series is read only after
  the first poll, a minute in : the `Cozytouch` connectivity sensor is
  unknown until then. The browser runs with `--disable-partial-raster` :
  without it a dialog's icons came out in two paints under load, a few
  pixels apart (2026-12-12). In CI it runs only on a pull request labelled
  `family-shots` (maintainer, 2026-12-11 : not at every push).
  `docs/decisions.md`, *The families are compared before and after*.
- **A beta is `YEAR.MONTH.<n>b<issue>`**, n counting that issue's betas
  from 1 : the first for #246 is `2026.12.1b246`, whatever other issues'
  betas reached. A build meant for one tester, not for everybody on betas,
  is dated 2000 instead (`2000.1.1b260`), and the manifest goes back before
  the merge. `docs/decisions.md`, *A beta is a prerelease named after
  its issue*.
- Releases are the maintainer's call : never run the release workflow, tag or
  `gh release create`.
- Anything that logs into the real account is run by the maintainer, not by an
  agent. A refused login is what can lock the account ; match `account/account.py`'s
  token request byte for byte before pointing a script at it.
- Research findings live under `docs/research/` (how the apps were read,
  the corpus) ; the local `research/` folder is gone. Never commit the APK,
  decompiled code or vendor UI text : `docs/research/methods.md`.
- The README contact address is a deliberate public alias ; never change it.
- To see a change in Home Assistant, use the `verify-cozytouch` skill : a
  local HA against a fake cloud, with screenshots. Never the real account.
- Python changes on a running Home Assistant need a full restart ; reloading
  the entry keeps the cached module.
- Only the HUB Navizone (1758), its rooms (557-561) and THZONE (1505-1507) can
  be checked on hardware. Say so when a change touches anything else.
