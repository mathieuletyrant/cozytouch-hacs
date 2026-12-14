## Device families, before and after

Integration at `b15767d` (before) against `f3db384` (after), Home Assistant 2026.11.1, fake cloud.

| Family | Kind | What it is | Pages | Verdict |
| ------ | ---- | ---------- | ----- | ------- |
| `navizone` | Air conditioner | HUB Navizone (1758) and three ducted rooms (557-559), the maintainer's own | 7 | identical |
| `takao` | Air conditioner | Hub IO Atlantic (2449) and three Takao M2 split rooms, issue #246 | 7 | identical |
| `murao` | Air conditioner | Hub IO Atlantic (2449) and two Murao Access split rooms, issue #224 | 5 | identical |
| `sauter_radiators` | Radiator | Hub IO Sauter (2447) and ten rooms of Sauter radiators (Malao, Ipala, Alutu), issue #237 | 22 | identical |
| `divali_neo` | Radiator | HUB Atlantic Cozytouch (1457) and two rooms of Divali Neo radiators on the lifestyle program, a consumption series per room, issue #291 | 6 | identical |
| `riva` | Radiator | Two Thermor Riva 5 radiators (1560) on their own, issue #233 | 4 | identical |
| `alfea_s` | Heat pump | Alfea Excellia S heat pump (1691), water circuits and room, issue #110 | 6 | identical |
| `extensa_s_duo` | Heat pump, hot-water tank, towel rail | Alfea Extensa S Duo heat pump (2303) over Magellan, its water circuit, room and tank (1376), and a MARAPI 2 towel rail (2416), issue #298 | 10 | identical |
| `alfea_duo` | Heat pump, hot-water tank | Alfea Excellia Duo AI (73) over Overkiz : heat pump, tank, heating and cooling zone, issue #229 | 6 | identical |
| `alfea_extensa` | Heat pump | PassAPC heat pump and zone over Overkiz, on an account with no Magellan device, a tester's dump | 4 | identical |
| `naema` | Boiler, hot-water tank, towel rail | Naema 2 Duo 35 boiler (64), tank and zone, and a towel dryer, over Overkiz, issue #252 | 6 | identical |
| `pagosa` | Water heater | Sauter Pagosa 270 L thermodynamic water heater and its energy meter over Overkiz, on an account with no Magellan device, from gduteil/cozytouch#210 | 2 | **changed** : 2 page(s), states |
| `duralis` | Water heater | Atlantic Duralis ACI HYB water heater (393) with consumption, synthetic | 2 | identical |
| `calypso` | Water heater | Calypso Split thermodynamic water heater (1369) beside a Hub IO Sauter, issue #68 | 12 | identical |
| `thermostat` | Thermostat | CozyBox (2449), a room (557) holding an occupancy program and its connected thermostat (1505), issue #278 | 4 | identical |

### pagosa

Pages : `pagosa--water_heater_pagosa_chauffe_eau.png`, `pagosa.png`

```diff
--- before
+++ after
@@ -1,10 +1,51 @@
 {
  "pagosa (None)": {
-  "sensor.pagosa_consigne": {
+  "number.pagosa_consigne": {
    "@device_class": "temperature",
    "@friendly_name": "Pagosa Consigne",
-   "@state_class": "measurement",
+   "@max": 62,
+   "@min": 50,
+   "@mode": "box",
+   "@step": 1,
    "@unit_of_measurement": "°C",
    "state": "50"
+  },
+  "number.pagosa_duree_du_boost": {
+   "@friendly_name": "Pagosa Durée du boost",
+   "@max": 7,
+   "@min": 1,
+   "@mode": "box",
+   "@step": 1,
+   "@unit_of_measurement": "d",
+   "state": "1"
+  },
+  "select.pagosa_mode_de_chauffe": {
+   "@friendly_name": "Pagosa Mode de chauffe",
+   "@options": [
+    "auto_mode",
+    "manual_eco_inactive",
+    "manual_eco_active"
+   ],
+   "state": "auto_mode"
+  },
+  "sensor.pagosa_boost_restant": {
+   "@device_class": "duration",
+   "@friendly_name": "Pagosa Boost restant",
+   "@unit_of_measurement": "d",
+   "state": "0"
+  },
+  "sensor.pagosa_capacite_du_ballon": {
+   "@device_class": "volume_storage",
+   "@friendly_name": "Pagosa Capacité du ballon",
+   "@unit_of_measurement": "L",
+   "state": "270"
+  },
+  "sensor.pagosa_creneaux_horaires": {
+   "@friendly_name": "Pagosa Créneaux horaires",
+   "state": "02:00-07:00, 14:00-18:00"
+  },
+  "sensor.pagosa_duree_d_absence": {
+   "@friendly_name": "Pagosa Durée d'absence",
+   "state": "0"
   },
   "sensor.pagosa_energie": {
@@ -15,10 +56,43 @@
    "state": "4461.402"
   },
-  "sensor.pagosa_temp_exterieure": {
+  "sensor.pagosa_plage_de_chauffe": {
+   "@device_class": "enum",
+   "@friendly_name": "Pagosa Plage de chauffe",
+   "@options": [
+    "pac24h_elec24h",
+    "pac_prog_elec_prog"
+   ],
+   "state": "pac_prog_elec_prog"
+  },
+  "sensor.pagosa_temperature_de_l_eau": {
    "@device_class": "temperature",
-   "@friendly_name": "Pagosa Temp. extérieure",
+   "@friendly_name": "Pagosa Température de l'eau",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
    "state": "52"
+  },
+  "switch.pagosa_boost_eau_chaude": {
+   "@friendly_name": "Pagosa Boost eau chaude",
+   "state": "off"
+  },
+  "water_heater.pagosa_chauffe_eau": {
+   "@current_temperature": 52,
+   "@friendly_name": "Pagosa Chauffe-eau",
+   "@max_temp": 62,
+   "@min_temp": 50,
+   "@operation_list": [
+    "auto_mode",
+    "manual_eco_inactive",
+    "manual_eco_active",
+    "boost"
+   ],
+   "@operation_mode": "auto_mode",
+   "@supported_features": 3,
+   "@target_temp_high": null,
+   "@target_temp_low": null,
+   "@target_temp_step": 1,
+   "@temperature": 50,
+   "@temperature_unit": "°C",
+   "state": "auto_mode"
   }
  }
```
