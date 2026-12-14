<div align="center">

<img src="custom_components/cozytouch/brand/icon.png" width="96" alt="Cozytouch" />

# Cozytouch

**Your Atlantic, Thermor and Sauter devices in Home Assistant, through the Cozytouch cloud.**
Boilers, heat pumps, water heaters, towel rails, radiators and air conditioners.

[![Release](https://img.shields.io/github/v/release/mathieuletyrant/cozytouch-hacs?color=3b5bdb)](https://github.com/mathieuletyrant/cozytouch-hacs/releases)
![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2025.12%2B-41bdf5?logo=homeassistant&logoColor=white)
[![Custom repository](https://img.shields.io/badge/Marketplace%20%2F%20HACS-custom%20repository-41bdf5)](#-installation)
[![Discord](https://img.shields.io/badge/Discord-join-5865f2?logo=discord&logoColor=white)](https://discord.gg/DyVCfaaT9w)
[![Cozytouch cloud](https://img.shields.io/endpoint?url=https%3A%2F%2Fstatus.cozytouch.workers.dev%2Fapi%2Fbadge)](https://status.cozytouch.workers.dev)

</div>

## 🎯 Is it for you?

**If your device is in the Cozytouch app, yes.** Atlantic Cozytouch, Thermor
Cozytouch or Sauter Cozytouch : it is the same cloud behind the three, and
the aim is that whatever the app shows and drives, Home Assistant does too.

| Your device | Today |
| ----------- | ----- |
| Air conditioner, radiator, towel rail, water heater or heat pump behind a Cozytouch bridge or its own Wi-Fi | Works, controls included, even a model nobody reported yet. |
| Heat pump, boiler or hybrid with its zones and tank ; a thermodynamic water heater on its own | Works, controls included. |
| Anything else the app shows | Connects and shows its sensors. Its controls come with the first owner who asks. |

One login for all of it : Atlantic runs two protocols behind the Cozytouch
brand, Magellan and Overkiz, and the app speaks both. So does this
integration, each device going through the protocol the app uses for it.

**Something missing, wrong, or not showing at all ?**
[Open a device report](#-something-missing-or-wrong) : a diagnostics file
and a few screenshots of your app are what it takes, and that is how every
device here was added.

Not covered : what the Cozytouch app itself does not drive, and local
control without Atlantic's cloud.

> [!IMPORTANT]
> **2027.1 becomes Cozytouch Cloud**, with its own name and logo.
>
> - **Now**: install 2026.12. Nothing else to do.
> - **When 2027.1 is out**: open **Settings → Repairs** and follow the notice. Your devices, entities and history are kept.
> - **Never** click *Update* on 2027.1, and never *Delete and uninstall*.

## ✨ Features

**Control**

- 🌡️ **Climate**: temperature, modes, presets, fan and swing where the hardware has them
- 🚿 **Water heater**: the hot-water modes the tank declares, and its setpoint,
  a heat pump's or a boiler's tank included
- ✈️ **Away mode** for the whole account, from a switch, an action or your voice
- 🗓️ **Weekly programs** the device runs on its own: read, written, shown as calendars

**Read**

- 📊 **Sensors** per device: temperatures, energy, Wi-Fi signal, decoded error codes
- ⚡ **Today's consumption**: energy (peak and off-peak), cost and water, where the installation reports it
- 💶 **Energy price**: the plan (base, or peak and off-peak) and the price per kWh the Cozytouch app uses for that cost
- 🔔 **Device triggers** for program changes and overrides
- 🛠️ **Repairs** for device faults, in Atlantic's own words

**App**

- 🔎 Devices typed from what the API says about them: no supported-devices list to wait for
- 🗣️ Assist tools to read programs and set an absence by voice
- 🌍 English, French, Spanish, German and Italian
- 🔁 One login and one poll a minute per account, plus a re-read after every change

## 📦 Installation

### With the Marketplace or HACS

[![Open in the Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=mathieuletyrant&repository=cozytouch-hacs&category=integration)

Or by hand: **⋮ → Custom repositories**, add
`https://github.com/mathieuletyrant/cozytouch-hacs`, type **Integration**.
Open **Cozytouch**, **Install**, then restart Home Assistant. The Marketplace
(Home Assistant 2026.11+) needs a GitHub account connected for custom
repositories.

The Marketplace warns that this replaces the built-in `cozytouch`
integration: Home Assistant ships a `cozytouch` entry that only points to its
Overkiz integration, and it is why the
integration is moving to its own domain.

### Manually

Copy `custom_components/cozytouch` into your `config/custom_components/`
and restart Home Assistant.

## ⚙️ Configuration

**Settings → Devices & Services → Add integration → Cozytouch**, then your
Cozytouch app credentials. Tick the devices you want: you get one entry for
the account, with a device each.

- **Add device** on the integration page adds one later.
- **Configure** has *Create entities for unknown capabilities*, for working
  out what an unnamed value means.

## 🗓️ Programs

The device keeps running its weekly program when Home Assistant is off.
Reach it with the `cozytouch.set_schedule` and `cozytouch.get_schedule`
actions, the calendars, five device triggers, Assist, or the
`custom:cozytouch-schedule-card` the integration serves. Ten slots a day,
whole degrees, heating and cooling.

A zone behind an Overkiz heat pump works differently: its program is up to
three comfort periods a day, eco outside them. It shows as a calendar, the
card edits its periods, and `cozytouch.set_schedule` takes `periods` there
instead of `slots`.

A thermostat that keeps occupancy states (presence, absence, night) in
place of temperatures takes a `state` per slot, and the card offers the
three as a choice.

![The schedule card, one program open and one closed.](docs/images/schedule-card.png)

📖 Everything in [docs/scheduling.md](docs/scheduling.md).

## ✈️ Away mode

The absence belongs to the account: turning it on sets every device that
has one. Set the dates on the device page and turn the *Away mode* switch on,
or in one action:

```yaml
action: cozytouch.set_away_mode
target:
  entity_id: switch.boiler_away_mode
data:
  duration: {days: 7}            # or start / end
```

`cozytouch.clear_away_mode` ends it.

An Overkiz heat pump has its own *Absence* switch and its two dates, on the
heat pump's page; both actions reach it through any of its entities.

## ❓ Something missing or wrong

Open a [device report](https://github.com/mathieuletyrant/cozytouch-hacs/issues/new?template=device_report.yml)
with three things:

1. **The diagnostics file**: **Settings → Devices & Services → Cozytouch → ⋮ →
   Download diagnostics**. One file covers the whole account, credentials and
   address removed.
2. **Screenshots of the Cozytouch app**: the dump says what a device
   *reports*, only the app says what you can *do* with it.
3. **What you expected and what you got.**

When a device reports values nothing names yet, Home Assistant says so in
**Repairs** and links to that form. Nothing is broken; it clears itself once
the mapping catches up.

💬 Questions, help setting it up, or just to talk about your devices: the
[Discord](https://discord.gg/DyVCfaaT9w).

Anything that is not about a device, or that you would rather not post in
public: <midtown_saucers9e@icloud.com>.

## 🙏 Credits

This integration started as a fork of [gduteil/cozytouch](https://github.com/gduteil/cozytouch)
and is now maintained independently. Device mappings came from people who
owned the hardware:

| Device | modelId | By |
| ------ | ------: | -- |
| ACI HYB water heaters (PHAZY / AQUEO / DURALIS) | 386-394 | [@FreeTHX](https://github.com/FreeTHX), [@beorn-](https://github.com/beorn-) |
| Doris étroit 1300W CARAT | 1595 | [@tomcastleman](https://github.com/tomcastleman) |
| Doris étroit 1500W BLC | 1588 | [@jojeju9428](https://github.com/jojeju9428) |
| Calypso connecté | 1658 | [@picosam](https://github.com/picosam) |
| FLAT/S4 IOTHUB gateway | 1763 | [@Joonel](https://github.com/Joonel) |
| Thermor Malicio 3 65L | 1962 | [@genmllc](https://github.com/genmllc) |
| Egeo VS 250L | 2346 | [@Mathieu-Pasco-Breillot](https://github.com/Mathieu-Pasco-Breillot) |
| Explorer EVO 3 (270L) | 2374 | [@StefanWokusch](https://github.com/StefanWokusch) |
| Calypso SPLIT VM 200L | 1368 | [@mplessis](https://github.com/mplessis) |
| CV5 Aeromax Premium 100L | 1669 | [@Racailloux](https://github.com/Racailloux) |

The consumption sensors come from [@mmnlfrrr](https://github.com/mmnlfrrr)'s
fork, which worked out the endpoint on a Duralis ACI HYB.

🛠️ Developing: [CLAUDE.md](CLAUDE.md) · 🧭 Decisions: [docs/decisions.md](docs/decisions.md) · 🔌 API: [docs/api-surface.md](docs/api-surface.md) · ⚖️ Licence: [MIT](LICENSE)
