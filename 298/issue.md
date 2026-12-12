# Alfea Extensa S Duo: water_heater entity stays unknown

romubaron :

**Device:** Alfea Extensa S Duo (Atlantic), model 024420, read through Magellan and Overkiz. Cozytouch Cloud 2027.1.2b240.

**What I expected:** the hot-water tank's water_heater entity to show its state, operation mode and current temperature.

**What I got:**

• water_heater.…_eau_chaude: state unknown, operation_mode: null, current_temperature: null, operation_list: ["manual"], temperature: 55.
• Meanwhile, on the same device, the temperature sensor reads 55.02 °C, the applied setpoint 55 °C, and the hot-water switch is on. So the data is there; only the water_heater entity doesn't use it.
• The hot-water mode select is also unknown.
• Smaller point, possibly the Overkiz read-only part you mentioned: the Overkiz pump counters (CH / DHW hours and starts) all read 0.

Everything else looks right: the heating circuit, outdoor and boiler temperatures, water pressure, consumption and today's energy.

**Also:** on the same account, entities for a MARAPI 2 750W towel rail were dropped at setup because their unique IDs collided:

```
2026-12-12 11:30:58.835+01:00 ERROR (MainThread) [homeassistant.components.datetime] Platform cozytouch_cloud does not generate unique IDs. ID 01M9MWWE1P83XT0PYN1WM3Q8M4_0 already exists - ignoring datetime.marapi_2_0750w_blc_absence_debut
2026-12-12 11:30:58.836+01:00 ERROR (MainThread) [homeassistant.components.datetime] Platform cozytouch_cloud does not generate unique IDs. ID 01M9MWWE1P83XT0PYN1WM3Q8M4_1 already exists - ignoring datetime.marapi_2_0750w_blc_absence_fin
2026-12-12 11:31:01.542+01:00 ERROR (MainThread) [homeassistant.components.sensor] Platform cozytouch_cloud does not generate unique IDs. ID 01M9MWWE1P83XT0PYN1WM3Q8M4_0 already exists - ignoring sensor.marapi_2_0750w_blc_absence_debut
2026-12-12 11:31:01.543+01:00 ERROR (MainThread) [homeassistant.components.sensor] Platform cozytouch_cloud does not generate unique IDs. ID 01M9MWWE1P83XT0PYN1WM3Q8M4_1 already exists - ignoring sensor.marapi_2_0750w_blc_absence_fin
```

The away-mode start/end entities seem to use `<subentry>_0` / `<subentry>_1` as unique IDs, with no platform or capability in them.

Diagnostics file attached.

---

romubaron :

Diagnostics attached. Looking at the DHW device (DHW_0 DEFAULT, modelId 1376): domestic_hot_water_mode (87) reports 2, which is not in the device's HeatingModes ({0: manual, 3: eco_plus, 4: prog}). That is probably why operation_mode is null and the entity unknown. dhw_temperature (111) is there (55.16) but not used as current_temperature.

The pump counters (25/26/28/29) are really 0 in the API and never updated, so that part is not your bug.

Small thing: serial numbers are redacted in consumptions, but still appear in clear in the device values (capabilities 94 and 335 on the heat pump, 98 on the MARAPI).

---

romubaron :

Diagnostics: https://gist.github.com/romubaron/bff7f9791510f03e5667f38071118baa

Looking at the DHW device (`DHW_0 DEFAULT`, modelId 1376):

- `domestic_hot_water_mode` (87) reports `2`, which is not in the device's `HeatingModes` (`{0: manual, 3: eco_plus, 4: prog}`). That is probably why `operation_mode` is null and the entity `unknown`.
- `dhw_temperature` (111) is there (`55.16`) but not used as `current_temperature`.

The pump counters (25/26/28/29) are really `0` in the API and never updated, so that part is not your bug.

Small thing: serial numbers are redacted in `consumptions`, but still appear in clear in the device values (capabilities 94 and 335 on the heat pump, 98 on the MARAPI).

<details><summary>DHW device values</summary>

```
"86": "1"       domestic_hot_water
"87": "2"       domestic_hot_water_mode
"111": "55.16"  dhw_temperature
"231": "55.0"   target_temperature
"168": "32001"  available_dhw_modes
```
</details>


---

mathieuletyrant :

Hello @romubaron, thanks for the report and the dump!

Fixed in #301, shipping in the next release: the hot water entity now shows its mode and current temperature, and serial numbers are redacted from the diagnostics. The MARAPI duplicate IDs are already fixed in a newer version than your beta.

Feel free to reopen if anything is still off after updating!
