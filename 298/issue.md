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
