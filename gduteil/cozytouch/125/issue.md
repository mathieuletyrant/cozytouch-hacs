# Alfea Duo M full integration ?

ricobal :

Hi, 
I was wondering if a full integration of Atlantic Alfea M Duo heat pump is forecasted ?
When I install it in HA, I can choose Alfea M (2 choices). Both choices give different sensors and entities. And in the entity list, some are missing like all concerning hot water management.
Many thanks.
Eric

---

Studio-Carlos :

Hi Eric, same range here — Alfea M (2026, non-Duo) with a Navilink 228
Radio-Connect. I can answer part of your question and add data for the
mapping.

**The two "Alfea M" choices**

They are two distinct modelIds on the same gateway:

- modelId 1941, productId 54, 51 capabilities — main unit
- modelId 2136, productId 58, 13 capabilities — hydraulic sensors

Neither is mapped, so both fall back to "Unknown product".

**About the missing hot water entities**

The device list is not limited to the two Alfea M entries. My setup also
exposes:

- ROOM_0, modelId 557 — mapped as "Air Conditioner"
- DHW_0 DEFAULT, modelId 1376 — mapped as "Calypso Split"
- TESC_0 DEFAULT, modelId 1388 — mapped as "Doris étroit 1500W BLC",
  only 4 capabilities, nothing useful on this machine

Each has to be added as a separate config entry. Once DHW_0 was added I
got tank temperature, DHW setpoint, electric backup status, boost and
the hot water on/off switch. ROOM_0 gives a working climate entity with
setpoint and modes. That may be what you are missing.

**What already works**

Read and write are both fine through those two mappings. Toggling the
boost switch is confirmed to trigger BOOST mode on the machine's own
display, and it comes back off correctly. Round trip takes a few
minutes through the cloud.

**Capabilities I could identify by cross-checking with the machine**

On modelId 1941:
- 88 = commercial reference (returns "024289" on my unit)
- 94 and 335 = serial number
- 109 = boiler temperature
- 119 = outdoor temperature
- 179 = wifi signal, dBm
- 23 and 342 = DHW setpoint
- 315 = zone 1 delegation duration, in seconds
- 222 = away mode timestamps, [start, end]

On modelId 2136:
- 100 = water pressure in bar, matches the value on the machine display
- 109 and 116 = temperatures

**One side note**

The setup returns `rateLimit: 30`, so one request every 30 seconds. The
hub polls every 60 seconds per device and this machine creates five
entries, which puts it over the limit. Might be worth a shared
coordinator per gateway rather than per device.

Anonymized JSON dump attached — location, serial numbers and all IDs
removed. Happy to test a mapping and report back, and I can re-enable
any Capability_ entity if you need a specific value read.

Carlos

[Cozytouch-anonymized.json](https://github.com/user-attachments/files/31192432/Cozytouch-anonymized.json)
