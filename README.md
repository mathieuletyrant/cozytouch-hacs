## Device families, before and after

Integration at `b903f47` (before) against `b79c4f5` (after), Home Assistant 2026.11.1, fake cloud.

| Family | Kind | What it is | Pages | Verdict |
| ------ | ---- | ---------- | ----- | ------- |
| `navizone` | Air conditioner | HUB Navizone (1758) and three ducted rooms (557-559), the maintainer's own | 7 | identical |
| `takao` | Air conditioner | Hub IO Atlantic (2449) and three Takao M2 split rooms, issue #246 | 7 | identical |
| `murao` | Air conditioner | Hub IO Atlantic (2449) and two Murao Access split rooms, issue #224 | 5 | identical |
| `sauter_radiators` | Radiator | Hub IO Sauter (2447) and ten rooms of Sauter radiators (Malao, Ipala, Alutu), issue #237 | 22 | identical |
| `divali_neo` | Radiator | HUB Atlantic Cozytouch (1457) and two rooms of Divali Neo radiators on the lifestyle program, a consumption series per room, issue #291 | 6 | identical |
| `riva` | Radiator | Two Thermor Riva 5 radiators (1560) on their own, issue #233 | 4 | **changed** : 2 page(s), states |
| `alfea_s` | Heat pump | Alfea Excellia S heat pump (1691), water circuits and room, issue #110 | 6 | identical |
| `extensa_s_duo` | Heat pump, hot-water tank, towel rail | Alfea Extensa S Duo heat pump (2303) over Magellan, its water circuit, room and tank (1376), and a MARAPI 2 towel rail (2416), issue #298 | 10 | identical |
| `alfea_duo` | Heat pump, hot-water tank | Alfea Excellia Duo AI (73) over Overkiz : heat pump, tank, heating and cooling zone, issue #229 | 6 | identical |
| `alfea_extensa` | Heat pump | PassAPC heat pump and zone over Overkiz, on an account with no Magellan device, a tester's dump | 4 | identical |
| `naema` | Boiler, hot-water tank, towel rail | Naema 2 Duo 35 boiler (64), tank and zone, and a towel dryer, over Overkiz, issue #252 | 6 | identical |
| `pagosa` | Water heater | Sauter Pagosa 270 L thermodynamic water heater and its energy meter over Overkiz, on an account with no Magellan device | 2 | identical |
| `duralis` | Water heater | Atlantic Duralis ACI HYB water heater (393) with consumption, synthetic | 2 | identical |
| `calypso` | Water heater | Calypso Split thermodynamic water heater (1369) beside a Hub IO Sauter, issue #68 | 12 | identical |
| `thermostat` | Thermostat | CozyBox (2449), a room (557) holding an occupancy program and its connected thermostat (1505), issue #278 | 4 | identical |
| `naviclim` | Air conditioner | Naviclim (556), five Takao M2 rooms (557-561) and their nine units (562-570) | 19 | identical |
| `doris` | Towel rail | Atlantic Doris 2000 W towel rail (1577) on its own Wi-Fi | 2 | **changed** : 1 page(s), states |
| `hybrellia` | Hybrid heat pump, hot-water tank | Hybrellia hybrid heat pump (2145, 2146) over Magellan, its room and tank (1376) | 6 | identical |
| `naema_micro` | Boiler | Naema 3 Micro 25 gas boiler (1444) over Magellan | 2 | identical |
| `aqueo` | Water heater | Atlantic Aqueo ACI HYB 150 L water heater (390) | 2 | identical |

### riva

Pages : `riva_5_0750w_blc_bri-bis.png`, `riva_5_0750w_blc_bri.png`

```diff
--- before
+++ after
@@ -111,4 +111,13 @@
    "state": "24:00"
   },
+  "select.riva_5_0750w_blc_bri_type_de_boost_2": {
+   "@friendly_name": "RIVA 5 0750W BLC BRI  Type de boost",
+   "@icon": "mdi:fan",
+   "@options": [
+    "boost",
+    "drying"
+   ],
+   "state": "drying"
+  },
   "sensor.riva_5_0750w_blc_bri_absence_3": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Absence",
@@ -364,4 +373,13 @@
    "state": "24:00"
   },
+  "select.riva_5_0750w_blc_bri_type_de_boost": {
+   "@friendly_name": "RIVA 5 0750W BLC BRI  Type de boost",
+   "@icon": "mdi:fan",
+   "@options": [
+    "boost",
+    "drying"
+   ],
+   "state": "drying"
+  },
   "sensor.riva_5_0750w_blc_bri_absence": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Absence",
```

### doris

Pages : `doris_2000w_blc_bri.png`

```diff
--- before
+++ after
@@ -110,4 +110,13 @@
    "state": "01:00"
   },
+  "select.doris_2000w_blc_bri_type_de_boost": {
+   "@friendly_name": "DORIS 2000W BLC BRI Type de boost",
+   "@icon": "mdi:fan",
+   "@options": [
+    "boost",
+    "drying"
+   ],
+   "state": "drying"
+  },
   "sensor.doris_2000w_blc_bri_absence": {
    "@friendly_name": "DORIS 2000W BLC BRI Absence",
```
