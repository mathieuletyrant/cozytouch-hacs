## Device families, before and after

Integration at `be483ed` (before) against `cc25642` (after), Home Assistant 2026.11.1, fake cloud.

| Family | What it is | Pages | Verdict |
| ------ | ---------- | ----- | ------- |
| `navizone` | HUB Navizone (1758) and three ducted rooms (557-559), the maintainer's own | 7 | identical |
| `takao` | Hub IO Atlantic (2449) and three Takao M2 split rooms, issue #246 | 7 | identical |
| `murao` | Hub IO Atlantic (2449) and two Murao Access split rooms, issue #224 | 5 | identical |
| `sauter_radiators` | Hub IO Sauter (2447) and ten rooms of Sauter radiators (Malao, Ipala, Alutu), issue #237 | 22 | identical |
| `divali_neo` | HUB Atlantic Cozytouch (1457) and two rooms of Divali Neo radiators on the lifestyle program, a consumption series per room, issue #291 | 6 | identical |
| `riva` | Two Thermor Riva 5 radiators (1560) on their own, issue #233 | 4 | identical |
| `alfea_s` | Alfea Excellia S heat pump (1691), water circuits and room, issue #110 | 6 | identical |
| `extensa_s_duo` | Alfea Extensa S Duo heat pump (2303) over Magellan, its water circuit, room and tank (1376), and a MARAPI 2 towel rail (2416), issue #298 | 10 | **changed** : 2 page(s), states |
| `alfea_duo` | Alfea Excellia Duo AI (73) over Overkiz : heat pump, tank, heating and cooling zone, issue #229 | 6 | identical |
| `alfea_extensa` | PassAPC heat pump and zone over Overkiz, on an account with no Magellan device, a tester's dump | 4 | identical |
| `naema` | Naema 2 Duo 35 boiler (64), tank and zone, and a towel dryer, over Overkiz, issue #252 | 6 | identical |
| `duralis` | Atlantic Duralis ACI HYB water heater (393) with consumption, synthetic | 2 | identical |
| `calypso` | Calypso Split thermodynamic water heater (1369) beside a Hub IO Sauter, issue #68 | 12 | identical |
| `thermostat` | CozyBox (2449), a room (557) holding an occupancy program and its connected thermostat (1505), issue #278 | 4 | identical |

### extensa_s_duo

Pages : `dhw_0_default--water_heater_domestic_hot_water_eau_chaude.png`, `dhw_0_default.png`

```diff
--- before
+++ after
@@ -1,5 +1,5 @@
 {
  "alfea_extensa_s (Alfea Extensa S Duo)": {
-  "binary_sensor.alfea_extensa_s_cozytouch_2": {
+  "binary_sensor.alfea_extensa_s_cozytouch": {
    "@device_class": "connectivity",
    "@friendly_name": "Alfea Extensa S Cozytouch",
@@ -125,5 +125,5 @@
  },
  "alfea_extensa_s-bis (Alfea Extensa S Duo)": {
-  "binary_sensor.alfea_extensa_s_cozytouch": {
+  "binary_sensor.alfea_extensa_s_cozytouch_2": {
    "@device_class": "connectivity",
    "@friendly_name": "Alfea Extensa S Cozytouch",
@@ -213,7 +213,8 @@
    "@icon": "mdi:water-boiler",
    "@options": [
-    "manual"
+    "manual",
+    "eco_comfort_schedule"
    ],
-   "state": "unknown"
+   "state": "eco_comfort_schedule"
   },
   "sensor.domestic_hot_water_absence_debut": {
@@ -300,5 +301,5 @@
   },
   "water_heater.domestic_hot_water_eau_chaude": {
-   "@current_temperature": null,
+   "@current_temperature": 55.2,
    "@friendly_name": "DHW_0 DEFAULT Eau chaude",
    "@icon": "mdi:water-boiler",
@@ -306,7 +307,8 @@
    "@min_temp": 47.0,
    "@operation_list": [
-    "manual"
+    "manual",
+    "eco_comfort_schedule"
    ],
-   "@operation_mode": null,
+   "@operation_mode": "eco_comfort_schedule",
    "@supported_features": 3,
    "@target_temp_high": null,
@@ -315,5 +317,5 @@
    "@temperature": 55.0,
    "@temperature_unit": "°C",
-   "state": "unknown"
+   "state": "eco_comfort_schedule"
   }
  },
```
