## Device families, before and after

Integration at `7d7aff8` (before) against `62f527c` (after), Home Assistant 2026.11.1, fake cloud.

| Family | What it is | Pages | Verdict |
| ------ | ---------- | ----- | ------- |
| `navizone` | HUB Navizone (1758) and three ducted rooms (557-559), the maintainer's own | 7 | **changed** : 3 page(s), states |
| `takao` | Hub IO Atlantic (2449) and three Takao M2 split rooms, issue #246 | 7 | **changed** : 3 page(s), states |
| `murao` | Hub IO Atlantic (2449) and two Murao Access split rooms, issue #224 | 5 | **changed** : 2 page(s), states |
| `sauter_radiators` | Hub IO Sauter (2447) and ten rooms of Sauter radiators (Malao, Ipala, Alutu), issue #237 | 22 | **changed** : 20 page(s), states |
| `divali_neo` | HUB Atlantic Cozytouch (1457) and two rooms of Divali Neo radiators on the lifestyle program, a consumption series per room, issue #291 | 6 | **changed** : 3 page(s), states |
| `riva` | Two Thermor Riva 5 radiators (1560) on their own, issue #233 | 4 | **changed** : 2 page(s), states |
| `alfea_s` | Alfea Excellia S heat pump (1691), water circuits and room, issue #110 | 6 | **changed** : 5 page(s), states |
| `alfea_duo` | Alfea Excellia Duo AI (73) over Overkiz : heat pump, tank, heating and cooling zone, issue #229 | 6 | **changed** : 1 page(s), states |
| `alfea_extensa` | PassAPC heat pump and zone over Overkiz, on an account with no Magellan device, a tester's dump | 4 | **changed** : 1 page(s), states |
| `naema` | Naema 2 Duo 35 boiler (64), tank and zone, and a towel dryer, over Overkiz, issue #252 | 6 | **changed** : 1 page(s), states |
| `duralis` | Atlantic Duralis ACI HYB water heater (393) with consumption, synthetic | 2 | **changed** : 1 page(s), states |
| `calypso` | Calypso Split thermodynamic water heater (1369) beside a Hub IO Sauter, issue #68 | 12 | **changed** : 10 page(s), states |
| `thermostat` | CozyBox (2449), a room (557) holding an occupancy program and its connected thermostat (1505), issue #278 | 4 | **changed** : 2 page(s), states |

### navizone

Pages : `room_0.png`, `room_1.png`, `room_2.png`

```diff
--- before
+++ after
@@ -136,7 +136,7 @@
    "state": "off"
   },
-  "number.room_chambre_parentale_temperature_consigne": {
+  "number.room_chambre_parentale_temp_consigne": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Consigne",
+   "@friendly_name": "ROOM_0 Temp. consigne",
    "@max": 30.0,
    "@min": 16.0,
@@ -146,7 +146,7 @@
    "state": "17.0"
   },
-  "number.room_chambre_parentale_temperature_consigne_cool": {
+  "number.room_chambre_parentale_temp_consigne_cool": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Consigne Cool",
+   "@friendly_name": "ROOM_0 Temp. consigne cool",
    "@max": 35.0,
    "@min": 18.0,
@@ -293,7 +293,7 @@
    "state": "cool"
   },
-  "sensor.room_chambre_parentale_temperature_thermostat_z1": {
+  "sensor.room_chambre_parentale_temp_thermostat_z1": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Thermostat Z1",
+   "@friendly_name": "ROOM_0 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -383,7 +383,7 @@
    "state": "off"
   },
-  "number.room_bureau_temperature_consigne": {
+  "number.room_bureau_temp_consigne": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Température Consigne",
+   "@friendly_name": "ROOM_1 Temp. consigne",
    "@max": 30.0,
    "@min": 16.0,
@@ -393,7 +393,7 @@
    "state": "20.0"
   },
-  "number.room_bureau_temperature_consigne_cool": {
+  "number.room_bureau_temp_consigne_cool": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Température Consigne Cool",
+   "@friendly_name": "ROOM_1 Temp. consigne cool",
    "@max": 35.0,
    "@min": 18.0,
@@ -540,7 +540,7 @@
    "state": "cool"
   },
-  "sensor.room_bureau_temperature_thermostat_z1": {
+  "sensor.room_bureau_temp_thermostat_z1": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Température Thermostat Z1",
+   "@friendly_name": "ROOM_1 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -630,7 +630,7 @@
    "state": "off"
   },
-  "number.room_chambre_enfant_temperature_consigne": {
+  "number.room_chambre_enfant_temp_consigne": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_2 Température Consigne",
+   "@friendly_name": "ROOM_2 Temp. consigne",
    "@max": 30.0,
    "@min": 16.0,
@@ -640,7 +640,7 @@
    "state": "20.0"
   },
-  "number.room_chambre_enfant_temperature_consigne_cool": {
+  "number.room_chambre_enfant_temp_consigne_cool": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_2 Température Consigne Cool",
+   "@friendly_name": "ROOM_2 Temp. consigne cool",
    "@max": 35.0,
    "@min": 18.0,
@@ -787,7 +787,7 @@
    "state": "cool"
   },
-  "sensor.room_chambre_enfant_temperature_thermostat_z1": {
+  "sensor.room_chambre_enfant_temp_thermostat_z1": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_2 Température Thermostat Z1",
+   "@friendly_name": "ROOM_2 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

### takao

Pages : `room_0.png`, `room_1.png`, `room_2.png`

```diff
--- before
+++ after
@@ -154,7 +154,7 @@
    "state": "heat"
   },
-  "number.room_piece_1_temperature_consigne": {
+  "number.room_piece_1_temp_consigne": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Consigne",
+   "@friendly_name": "ROOM_0 Temp. consigne",
    "@max": 30.0,
    "@min": 16.0,
@@ -164,7 +164,7 @@
    "state": "21.0"
   },
-  "number.room_piece_1_temperature_consigne_cool": {
+  "number.room_piece_1_temp_consigne_cool": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Consigne Cool",
+   "@friendly_name": "ROOM_0 Temp. consigne cool",
    "@max": 30.0,
    "@min": 18.0,
@@ -279,7 +279,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_1_temperature_thermostat_z1": {
+  "sensor.room_piece_1_temp_thermostat_z1": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Thermostat Z1",
+   "@friendly_name": "ROOM_0 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -400,7 +400,7 @@
    "state": "off"
   },
-  "number.room_piece_3_temperature_consigne": {
+  "number.room_piece_3_temp_consigne": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Température Consigne",
+   "@friendly_name": "ROOM_1 Temp. consigne",
    "@max": 30.0,
    "@min": 16.0,
@@ -410,7 +410,7 @@
    "state": "21.0"
   },
-  "number.room_piece_3_temperature_consigne_cool": {
+  "number.room_piece_3_temp_consigne_cool": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Température Consigne Cool",
+   "@friendly_name": "ROOM_1 Temp. consigne cool",
    "@max": 30.0,
    "@min": 18.0,
@@ -525,7 +525,7 @@
    "state": "off"
   },
-  "sensor.room_piece_3_temperature_thermostat_z1": {
+  "sensor.room_piece_3_temp_thermostat_z1": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Température Thermostat Z1",
+   "@friendly_name": "ROOM_1 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -646,7 +646,7 @@
    "state": "heat"
   },
-  "number.room_piece_2_temperature_consigne": {
+  "number.room_piece_2_temp_consigne": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_2 Température Consigne",
+   "@friendly_name": "ROOM_2 Temp. consigne",
    "@max": 30.0,
    "@min": 16.0,
@@ -656,7 +656,7 @@
    "state": "21.0"
   },
-  "number.room_piece_2_temperature_consigne_cool": {
+  "number.room_piece_2_temp_consigne_cool": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_2 Température Consigne Cool",
+   "@friendly_name": "ROOM_2 Temp. consigne cool",
    "@max": 30.0,
    "@min": 18.0,
@@ -771,7 +771,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_2_temperature_thermostat_z1": {
+  "sensor.room_piece_2_temp_thermostat_z1": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_2 Température Thermostat Z1",
+   "@friendly_name": "ROOM_2 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

### murao

Pages : `room_0.png`, `room_1.png`

```diff
--- before
+++ after
@@ -153,7 +153,7 @@
    "state": "heat"
   },
-  "number.room_piece_2_temperature_consigne": {
+  "number.room_piece_2_temp_consigne": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Consigne",
+   "@friendly_name": "ROOM_0 Temp. consigne",
    "@max": 30.0,
    "@min": 16.0,
@@ -163,7 +163,7 @@
    "state": "18.0"
   },
-  "number.room_piece_2_temperature_consigne_cool": {
+  "number.room_piece_2_temp_consigne_cool": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Consigne Cool",
+   "@friendly_name": "ROOM_0 Temp. consigne cool",
    "@max": 30.0,
    "@min": 18.0,
@@ -273,7 +273,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_2_temperature_thermostat_z1": {
+  "sensor.room_piece_2_temp_thermostat_z1": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Thermostat Z1",
+   "@friendly_name": "ROOM_0 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -387,7 +387,7 @@
    "state": "heat"
   },
-  "number.room_piece_1_temperature_consigne": {
+  "number.room_piece_1_temp_consigne": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Température Consigne",
+   "@friendly_name": "ROOM_1 Temp. consigne",
    "@max": 30.0,
    "@min": 16.0,
@@ -397,7 +397,7 @@
    "state": "18.0"
   },
-  "number.room_piece_1_temperature_consigne_cool": {
+  "number.room_piece_1_temp_consigne_cool": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Température Consigne Cool",
+   "@friendly_name": "ROOM_1 Temp. consigne cool",
    "@max": 30.0,
    "@min": 18.0,
@@ -507,7 +507,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_1_temperature_thermostat_z1": {
+  "sensor.room_piece_1_temp_thermostat_z1": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Température Thermostat Z1",
+   "@friendly_name": "ROOM_1 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

### sauter_radiators

Pages : `cozybox.png`, `room_0--climate_room_piece_1_piece.png`, `room_0.png`, `room_1--climate_room_piece_2_piece.png`, `room_1.png`, `room_2--climate_room_piece_3_piece.png`, `room_2.png`, `room_3--climate_room_piece_4_piece.png`, `room_3.png`, `room_4--climate_room_piece_5_piece.png`, `room_4.png`, `room_5.png`, `room_6--climate_room_piece_7_piece.png`, `room_6.png`, `room_7--climate_room_piece_8_piece.png`, `room_7.png`, `room_8--climate_room_piece_9_piece.png`, `room_8.png`, `room_9--climate_room_piece_10_piece.png`, `room_9.png`

```diff
--- before
+++ after
@@ -109,8 +109,7 @@
    "@max_temp": 28.0,
    "@min_temp": 12.0,
-   "@preset_mode": "none",
+   "@preset_mode": "basic",
    "@preset_modes": [
-    "none",
-    "activity",
+    "basic",
     "prog",
     "override"
@@ -122,7 +121,17 @@
    "state": "heat"
   },
-  "number.room_piece_1_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Consigne",
+  "number.room_piece_1_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. absence",
+   "@max": 19.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "15.5"
+  },
+  "number.room_piece_1_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. consigne",
    "@max": 28.0,
    "@min": 12.0,
@@ -131,4 +140,24 @@
    "@unit_of_measurement": "°C",
    "state": "19.0"
+  },
+  "number.room_piece_1_temp_nuit": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. nuit",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "17.0"
+  },
+  "number.room_piece_1_temp_presence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. présence",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "20.0"
   },
   "select.room_piece_1_derogation_duree_z1": {
@@ -206,12 +235,11 @@
    "state": "0.0"
   },
+  "sensor.room_piece_1_evenements_imprevus": {
+   "@friendly_name": "ROOM_0 Événements imprévus",
+   "state": "off"
+  },
   "sensor.room_piece_1_mode_boost": {
    "@friendly_name": "ROOM_0 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "sensor.room_piece_1_mode_presence": {
-   "@friendly_name": "ROOM_0 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -227,7 +255,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_1_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Thermostat Z1",
+  "sensor.room_piece_1_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -239,14 +267,13 @@
    "state": "Pièce 1"
   },
+  "switch.room_piece_1_evenements_imprevus": {
+   "@device_class": "switch",
+   "@friendly_name": "ROOM_0 Événements imprévus",
+   "state": "off"
+  },
   "switch.room_piece_1_mode_boost": {
    "@device_class": "switch",
    "@friendly_name": "ROOM_0 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "switch.room_piece_1_mode_presence": {
-   "@device_class": "switch",
-   "@friendly_name": "ROOM_0 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -291,8 +318,7 @@
    "@max_temp": 28.0,
    "@min_temp": 12.0,
-   "@preset_mode": "none",
+   "@preset_mode": "basic",
    "@preset_modes": [
-    "none",
-    "activity",
+    "basic",
     "prog",
     "override"
@@ -304,7 +330,17 @@
    "state": "heat"
   },
-  "number.room_piece_2_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Température Consigne",
+  "number.room_piece_2_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. absence",
+   "@max": 19.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "15.5"
+  },
+  "number.room_piece_2_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. consigne",
    "@max": 28.0,
    "@min": 12.0,
@@ -313,4 +349,24 @@
    "@unit_of_measurement": "°C",
    "state": "19.0"
+  },
+  "number.room_piece_2_temp_nuit": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. nuit",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "17.0"
+  },
+  "number.room_piece_2_temp_presence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. présence",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "20.0"
   },
   "select.room_piece_2_derogation_duree_z1": {
@@ -366,4 +422,12 @@
    "state": "30_13_0_3_0"
   },
+  "sensor.room_piece_2_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_1 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.17"
+  },
   "sensor.room_piece_2_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -388,12 +452,37 @@
    "state": "0.0"
   },
+  "sensor.room_piece_2_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_1 Énergie aujourd'hui",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "1.13"
+  },
+  "sensor.room_piece_2_energie_heures_creuses_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_1 Énergie heures creuses aujourd'hui",
+   "@icon": "mdi:weather-night",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.24"
+  },
+  "sensor.room_piece_2_energie_heures_pleines_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_1 Énergie heures pleines aujourd'hui",
+   "@icon": "mdi:weather-sunny",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.89"
+  },
+  "sensor.room_piece_2_evenements_imprevus": {
+   "@friendly_name": "ROOM_1 Événements imprévus",
+   "state": "off"
+  },
   "sensor.room_piece_2_mode_boost": {
    "@friendly_name": "ROOM_1 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "sensor.room_piece_2_mode_presence": {
-   "@friendly_name": "ROOM_1 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -409,7 +498,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_2_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Température Thermostat Z1",
+  "sensor.room_piece_2_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -421,14 +510,13 @@
    "state": "Pièce 2"
   },
+  "switch.room_piece_2_evenements_imprevus": {
+   "@device_class": "switch",
+   "@friendly_name": "ROOM_1 Événements imprévus",
+   "state": "off"
+  },
   "switch.room_piece_2_mode_boost": {
    "@device_class": "switch",
    "@friendly_name": "ROOM_1 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "switch.room_piece_2_mode_presence": {
-   "@device_class": "switch",
-   "@friendly_name": "ROOM_1 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -473,8 +561,7 @@
    "@max_temp": 28.0,
    "@min_temp": 12.0,
-   "@preset_mode": "none",
+   "@preset_mode": "basic",
    "@preset_modes": [
-    "none",
-    "activity",
+    "basic",
     "prog",
     "override"
@@ -486,7 +573,17 @@
    "state": "heat"
   },
-  "number.room_piece_3_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_2 Température Consigne",
+  "number.room_piece_3_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_2 Temp. absence",
+   "@max": 18.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "15.5"
+  },
+  "number.room_piece_3_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_2 Temp. consigne",
    "@max": 28.0,
    "@min": 12.0,
@@ -495,4 +592,24 @@
    "@unit_of_measurement": "°C",
    "state": "17.0"
+  },
+  "number.room_piece_3_temp_nuit": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_2 Temp. nuit",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "17.0"
+  },
+  "number.room_piece_3_temp_presence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_2 Temp. présence",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "19.0"
   },
   "select.room_piece_3_derogation_duree_z1": {
@@ -548,4 +665,12 @@
    "state": "30_13_0_3_0"
   },
+  "sensor.room_piece_3_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_2 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.38"
+  },
   "sensor.room_piece_3_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -570,12 +695,37 @@
    "state": "0.0"
   },
+  "sensor.room_piece_3_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_2 Énergie aujourd'hui",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "2.52"
+  },
+  "sensor.room_piece_3_energie_heures_creuses_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_2 Énergie heures creuses aujourd'hui",
+   "@icon": "mdi:weather-night",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.62"
+  },
+  "sensor.room_piece_3_energie_heures_pleines_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_2 Énergie heures pleines aujourd'hui",
+   "@icon": "mdi:weather-sunny",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "1.9"
+  },
+  "sensor.room_piece_3_evenements_imprevus": {
+   "@friendly_name": "ROOM_2 Événements imprévus",
+   "state": "off"
+  },
   "sensor.room_piece_3_mode_boost": {
    "@friendly_name": "ROOM_2 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "sensor.room_piece_3_mode_presence": {
-   "@friendly_name": "ROOM_2 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -591,7 +741,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_3_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_2 Température Thermostat Z1",
+  "sensor.room_piece_3_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_2 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -603,14 +753,13 @@
    "state": "Pièce 3"
   },
+  "switch.room_piece_3_evenements_imprevus": {
+   "@device_class": "switch",
+   "@friendly_name": "ROOM_2 Événements imprévus",
+   "state": "off"
+  },
   "switch.room_piece_3_mode_boost": {
    "@device_class": "switch",
    "@friendly_name": "ROOM_2 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "switch.room_piece_3_mode_presence": {
-   "@device_class": "switch",
-   "@friendly_name": "ROOM_2 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -655,8 +804,7 @@
    "@max_temp": 28.0,
    "@min_temp": 12.0,
-   "@preset_mode": "none",
+   "@preset_mode": "basic",
    "@preset_modes": [
-    "none",
-    "activity",
+    "basic",
     "prog",
     "override"
@@ -668,7 +816,17 @@
    "state": "heat"
   },
-  "number.room_piece_4_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_3 Température Consigne",
+  "number.room_piece_4_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_3 Temp. absence",
+   "@max": 18.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "16.0"
+  },
+  "number.room_piece_4_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_3 Temp. consigne",
    "@max": 28.0,
    "@min": 12.0,
@@ -677,4 +835,24 @@
    "@unit_of_measurement": "°C",
    "state": "17.0"
+  },
+  "number.room_piece_4_temp_nuit": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_3 Temp. nuit",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "17.5"
+  },
+  "number.room_piece_4_temp_presence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_3 Temp. présence",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "19.0"
   },
   "select.room_piece_4_derogation_duree_z1": {
@@ -730,4 +908,12 @@
    "state": "30_13_0_3_0"
   },
+  "sensor.room_piece_4_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_3 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.46"
+  },
   "sensor.room_piece_4_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -752,12 +938,33 @@
    "state": "0.0"
   },
+  "sensor.room_piece_4_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_3 Énergie aujourd'hui",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "3.51"
+  },
+  "sensor.room_piece_4_energie_heures_creuses_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_3 Énergie heures creuses aujourd'hui",
+   "@icon": "mdi:weather-night",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "2.55"
+  },
+  "sensor.room_piece_4_energie_heures_pleines_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_3 Énergie heures pleines aujourd'hui",
+   "@icon": "mdi:weather-sunny",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.96"
+  },
   "sensor.room_piece_4_mode_boost": {
    "@friendly_name": "ROOM_3 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "sensor.room_piece_4_mode_presence": {
-   "@friendly_name": "ROOM_3 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -773,7 +980,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_4_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_3 Température Thermostat Z1",
+  "sensor.room_piece_4_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_3 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -789,10 +996,4 @@
    "@friendly_name": "ROOM_3 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "switch.room_piece_4_mode_presence": {
-   "@device_class": "switch",
-   "@friendly_name": "ROOM_3 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -837,8 +1038,7 @@
    "@max_temp": 28.0,
    "@min_temp": 12.0,
-   "@preset_mode": "none",
+   "@preset_mode": "basic",
    "@preset_modes": [
-    "none",
-    "activity",
+    "basic",
     "prog",
     "override"
@@ -850,7 +1050,17 @@
    "state": "heat"
   },
-  "number.room_piece_5_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_4 Température Consigne",
+  "number.room_piece_5_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_4 Temp. absence",
+   "@max": 18.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "16.0"
+  },
+  "number.room_piece_5_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_4 Temp. consigne",
    "@max": 28.0,
    "@min": 12.0,
@@ -859,4 +1069,24 @@
    "@unit_of_measurement": "°C",
    "state": "17.0"
+  },
+  "number.room_piece_5_temp_nuit": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_4 Temp. nuit",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "17.0"
+  },
+  "number.room_piece_5_temp_presence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_4 Temp. présence",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "19.0"
   },
   "select.room_piece_5_derogation_duree_z1": {
@@ -912,4 +1142,12 @@
    "state": "30_13_0_3_0"
   },
+  "sensor.room_piece_5_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_4 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.21"
+  },
   "sensor.room_piece_5_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -934,12 +1172,33 @@
    "state": "0.0"
   },
+  "sensor.room_piece_5_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_4 Énergie aujourd'hui",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "1.49"
+  },
+  "sensor.room_piece_5_energie_heures_creuses_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_4 Énergie heures creuses aujourd'hui",
+   "@icon": "mdi:weather-night",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.57"
+  },
+  "sensor.room_piece_5_energie_heures_pleines_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_4 Énergie heures pleines aujourd'hui",
+   "@icon": "mdi:weather-sunny",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.92"
+  },
   "sensor.room_piece_5_mode_boost": {
    "@friendly_name": "ROOM_4 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "sensor.room_piece_5_mode_presence": {
-   "@friendly_name": "ROOM_4 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -955,7 +1214,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_5_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_4 Température Thermostat Z1",
+  "sensor.room_piece_5_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_4 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -971,10 +1230,4 @@
    "@friendly_name": "ROOM_4 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "switch.room_piece_5_mode_presence": {
-   "@device_class": "switch",
-   "@friendly_name": "ROOM_4 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -1021,6 +1274,5 @@
    "@preset_mode": "prog",
    "@preset_modes": [
-    "none",
-    "activity",
+    "basic",
     "prog",
     "override"
@@ -1032,7 +1284,37 @@
    "state": "heat"
   },
-  "number.room_piece_6_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_5 Température Consigne",
+  "number.room_piece_6_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_5 Temp. absence",
+   "@max": 18.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "16.0"
+  },
+  "number.room_piece_6_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_5 Temp. consigne",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "19.0"
+  },
+  "number.room_piece_6_temp_nuit": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_5 Temp. nuit",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "17.0"
+  },
+  "number.room_piece_6_temp_presence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_5 Temp. présence",
    "@max": 28.0,
    "@min": 12.0,
@@ -1121,9 +1403,4 @@
    "state": "off"
   },
-  "sensor.room_piece_6_mode_presence": {
-   "@friendly_name": "ROOM_5 Mode Présence",
-   "@icon": "mdi:account",
-   "state": "off"
-  },
   "sensor.room_piece_6_mode_prog": {
    "@friendly_name": "ROOM_5 Mode Prog",
@@ -1137,7 +1414,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_6_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_5 Température Thermostat Z1",
+  "sensor.room_piece_6_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_5 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -1153,10 +1430,4 @@
    "@friendly_name": "ROOM_5 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "switch.room_piece_6_mode_presence": {
-   "@device_class": "switch",
-   "@friendly_name": "ROOM_5 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -1201,8 +1472,7 @@
    "@max_temp": 28.0,
    "@min_temp": 12.0,
-   "@preset_mode": "none",
+   "@preset_mode": "basic",
    "@preset_modes": [
-    "none",
-    "activity",
+    "basic",
     "prog",
     "override"
@@ -1214,7 +1484,17 @@
    "state": "heat"
   },
-  "number.room_piece_7_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_6 Température Consigne",
+  "number.room_piece_7_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_6 Temp. absence",
+   "@max": 18.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "15.5"
+  },
+  "number.room_piece_7_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_6 Temp. consigne",
    "@max": 28.0,
    "@min": 12.0,
@@ -1223,4 +1503,24 @@
    "@unit_of_measurement": "°C",
    "state": "17.0"
+  },
+  "number.room_piece_7_temp_nuit": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_6 Temp. nuit",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "17.0"
+  },
+  "number.room_piece_7_temp_presence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_6 Temp. présence",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "19.0"
   },
   "select.room_piece_7_derogation_duree_z1": {
@@ -1276,4 +1576,12 @@
    "state": "30_13_0_3_0"
   },
+  "sensor.room_piece_7_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_6 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-02T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.15"
+  },
   "sensor.room_piece_7_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -1298,12 +1606,33 @@
    "state": "117.0"
   },
+  "sensor.room_piece_7_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_6 Énergie aujourd'hui",
+   "@last_reset": "2026-12-02T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "1.11"
+  },
+  "sensor.room_piece_7_energie_heures_creuses_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_6 Énergie heures creuses aujourd'hui",
+   "@icon": "mdi:weather-night",
+   "@last_reset": "2026-12-02T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.45"
+  },
+  "sensor.room_piece_7_energie_heures_pleines_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_6 Énergie heures pleines aujourd'hui",
+   "@icon": "mdi:weather-sunny",
+   "@last_reset": "2026-12-02T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.66"
+  },
   "sensor.room_piece_7_mode_boost": {
    "@friendly_name": "ROOM_6 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "sensor.room_piece_7_mode_presence": {
-   "@friendly_name": "ROOM_6 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -1319,7 +1648,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_7_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_6 Température Thermostat Z1",
+  "sensor.room_piece_7_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_6 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -1335,10 +1664,4 @@
    "@friendly_name": "ROOM_6 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "switch.room_piece_7_mode_presence": {
-   "@device_class": "switch",
-   "@friendly_name": "ROOM_6 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -1383,8 +1706,7 @@
    "@max_temp": 28.0,
    "@min_temp": 12.0,
-   "@preset_mode": "none",
+   "@preset_mode": "basic",
    "@preset_modes": [
-    "none",
-    "activity",
+    "basic",
     "prog",
     "override"
@@ -1396,7 +1718,17 @@
    "state": "heat"
   },
-  "number.room_piece_8_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_7 Température Consigne",
+  "number.room_piece_8_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_7 Temp. absence",
+   "@max": 18.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "15.5"
+  },
+  "number.room_piece_8_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_7 Temp. consigne",
    "@max": 28.0,
    "@min": 12.0,
@@ -1405,4 +1737,24 @@
    "@unit_of_measurement": "°C",
    "state": "17.0"
+  },
+  "number.room_piece_8_temp_nuit": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_7 Temp. nuit",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "17.0"
+  },
+  "number.room_piece_8_temp_presence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_7 Temp. présence",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "19.0"
   },
   "select.room_piece_8_derogation_duree_z1": {
@@ -1458,4 +1810,12 @@
    "state": "30_13_0_3_0"
   },
+  "sensor.room_piece_8_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_7 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-09T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.19"
+  },
   "sensor.room_piece_8_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -1480,12 +1840,33 @@
    "state": "0.0"
   },
+  "sensor.room_piece_8_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_7 Énergie aujourd'hui",
+   "@last_reset": "2026-12-09T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "1.24"
+  },
+  "sensor.room_piece_8_energie_heures_creuses_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_7 Énergie heures creuses aujourd'hui",
+   "@icon": "mdi:weather-night",
+   "@last_reset": "2026-12-09T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.25"
+  },
+  "sensor.room_piece_8_energie_heures_pleines_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_7 Énergie heures pleines aujourd'hui",
+   "@icon": "mdi:weather-sunny",
+   "@last_reset": "2026-12-09T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.99"
+  },
   "sensor.room_piece_8_mode_boost": {
    "@friendly_name": "ROOM_7 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "sensor.room_piece_8_mode_presence": {
-   "@friendly_name": "ROOM_7 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -1501,7 +1882,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_8_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_7 Température Thermostat Z1",
+  "sensor.room_piece_8_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_7 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -1517,10 +1898,4 @@
    "@friendly_name": "ROOM_7 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "switch.room_piece_8_mode_presence": {
-   "@device_class": "switch",
-   "@friendly_name": "ROOM_7 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -1565,8 +1940,7 @@
    "@max_temp": 28.0,
    "@min_temp": 12.0,
-   "@preset_mode": "none",
+   "@preset_mode": "basic",
    "@preset_modes": [
-    "none",
-    "activity",
+    "basic",
     "prog",
     "override"
@@ -1578,7 +1952,17 @@
    "state": "heat"
   },
-  "number.room_piece_9_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_8 Température Consigne",
+  "number.room_piece_9_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_8 Temp. absence",
+   "@max": 18.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "15.5"
+  },
+  "number.room_piece_9_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_8 Temp. consigne",
    "@max": 28.0,
    "@min": 12.0,
@@ -1587,4 +1971,24 @@
    "@unit_of_measurement": "°C",
    "state": "18.5"
+  },
+  "number.room_piece_9_temp_nuit": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_8 Temp. nuit",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "17.0"
+  },
+  "number.room_piece_9_temp_presence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_8 Temp. présence",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "19.0"
   },
   "select.room_piece_9_derogation_duree_z1": {
@@ -1640,4 +2044,12 @@
    "state": "30_13_0_3_0"
   },
+  "sensor.room_piece_9_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_8 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-09T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.12"
+  },
   "sensor.room_piece_9_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -1662,12 +2074,33 @@
    "state": "0.0"
   },
+  "sensor.room_piece_9_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_8 Énergie aujourd'hui",
+   "@last_reset": "2026-12-09T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.99"
+  },
+  "sensor.room_piece_9_energie_heures_creuses_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_8 Énergie heures creuses aujourd'hui",
+   "@icon": "mdi:weather-night",
+   "@last_reset": "2026-12-09T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.99"
+  },
+  "sensor.room_piece_9_energie_heures_pleines_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_8 Énergie heures pleines aujourd'hui",
+   "@icon": "mdi:weather-sunny",
+   "@last_reset": "2026-12-09T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0"
+  },
   "sensor.room_piece_9_mode_boost": {
    "@friendly_name": "ROOM_8 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "sensor.room_piece_9_mode_presence": {
-   "@friendly_name": "ROOM_8 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -1683,7 +2116,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_9_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_8 Température Thermostat Z1",
+  "sensor.room_piece_9_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_8 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -1699,10 +2132,4 @@
    "@friendly_name": "ROOM_8 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "switch.room_piece_9_mode_presence": {
-   "@device_class": "switch",
-   "@friendly_name": "ROOM_8 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -1747,8 +2174,7 @@
    "@max_temp": 28.0,
    "@min_temp": 12.0,
-   "@preset_mode": "none",
+   "@preset_mode": "basic",
    "@preset_modes": [
-    "none",
-    "activity",
+    "basic",
     "prog",
     "override"
@@ -1760,7 +2186,17 @@
    "state": "heat"
   },
-  "number.room_piece_10_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_9 Température Consigne",
+  "number.room_piece_10_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_9 Temp. absence",
+   "@max": 19.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "15.5"
+  },
+  "number.room_piece_10_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_9 Temp. consigne",
    "@max": 28.0,
    "@min": 12.0,
@@ -1769,4 +2205,24 @@
    "@unit_of_measurement": "°C",
    "state": "19.0"
+  },
+  "number.room_piece_10_temp_nuit": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_9 Temp. nuit",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "17.0"
+  },
+  "number.room_piece_10_temp_presence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_9 Temp. présence",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "20.0"
   },
   "select.room_piece_10_derogation_duree_z1": {
@@ -1822,4 +2278,12 @@
    "state": "30_13_0_3_0"
   },
+  "sensor.room_piece_10_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_9 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-09T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.59"
+  },
   "sensor.room_piece_10_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -1844,12 +2308,37 @@
    "state": "0.0"
   },
+  "sensor.room_piece_10_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_9 Énergie aujourd'hui",
+   "@last_reset": "2026-12-09T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "4.21"
+  },
+  "sensor.room_piece_10_energie_heures_creuses_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_9 Énergie heures creuses aujourd'hui",
+   "@icon": "mdi:weather-night",
+   "@last_reset": "2026-12-09T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "2.15"
+  },
+  "sensor.room_piece_10_energie_heures_pleines_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_9 Énergie heures pleines aujourd'hui",
+   "@icon": "mdi:weather-sunny",
+   "@last_reset": "2026-12-09T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "2.06"
+  },
+  "sensor.room_piece_10_evenements_imprevus": {
+   "@friendly_name": "ROOM_9 Événements imprévus",
+   "state": "off"
+  },
   "sensor.room_piece_10_mode_boost": {
    "@friendly_name": "ROOM_9 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "sensor.room_piece_10_mode_presence": {
-   "@friendly_name": "ROOM_9 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -1865,7 +2354,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_10_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_9 Température Thermostat Z1",
+  "sensor.room_piece_10_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_9 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -1877,14 +2366,13 @@
    "state": "Pièce 10"
   },
+  "switch.room_piece_10_evenements_imprevus": {
+   "@device_class": "switch",
+   "@friendly_name": "ROOM_9 Événements imprévus",
+   "state": "off"
+  },
   "switch.room_piece_10_mode_boost": {
    "@device_class": "switch",
    "@friendly_name": "ROOM_9 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "switch.room_piece_10_mode_presence": {
-   "@device_class": "switch",
-   "@friendly_name": "ROOM_9 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
```

### divali_neo

Pages : `hub_cozytouch.png`, `room_0.png`, `room_1.png`

```diff
--- before
+++ after
@@ -111,6 +111,5 @@
    "@preset_mode": "prog",
    "@preset_modes": [
-    "none",
-    "activity",
+    "basic",
     "prog",
     "override"
@@ -122,7 +121,37 @@
    "state": "heat"
   },
-  "number.room_piece_1_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Consigne",
+  "number.room_piece_1_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. absence",
+   "@max": 18.0,
+   "@min": 7.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "15.5"
+  },
+  "number.room_piece_1_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. consigne",
+   "@max": 28.0,
+   "@min": 7.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "19.0"
+  },
+  "number.room_piece_1_temp_nuit": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. nuit",
+   "@max": 28.0,
+   "@min": 7.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "17.0"
+  },
+  "number.room_piece_1_temp_presence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. présence",
    "@max": 28.0,
    "@min": 7.0,
@@ -189,4 +218,12 @@
    "state": "OK"
   },
+  "sensor.room_piece_1_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_0 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "2.78"
+  },
   "sensor.room_piece_1_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -211,7 +248,18 @@
    "state": "0.0"
   },
-  "sensor.room_piece_1_mode_presence": {
-   "@friendly_name": "ROOM_0 Mode Présence",
-   "@icon": "mdi:account",
+  "sensor.room_piece_1_detection_fenetre_ouverte": {
+   "@friendly_name": "ROOM_0 Détection fenêtre ouverte",
+   "state": "on"
+  },
+  "sensor.room_piece_1_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_0 Énergie aujourd'hui",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "13.77"
+  },
+  "sensor.room_piece_1_evenements_imprevus": {
+   "@friendly_name": "ROOM_0 Événements imprévus",
    "state": "off"
   },
@@ -220,4 +268,8 @@
    "@icon": "mdi:clock-outline",
    "state": "on"
+  },
+  "sensor.room_piece_1_planification_adaptative": {
+   "@friendly_name": "ROOM_0 Planification adaptative",
+   "state": "off"
   },
   "sensor.room_piece_1_room": {
@@ -227,7 +279,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_1_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Thermostat Z1",
+  "sensor.room_piece_1_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -245,8 +297,12 @@
    "state": "off"
   },
-  "switch.room_piece_1_mode_presence": {
-   "@device_class": "switch",
-   "@friendly_name": "ROOM_0 Mode Présence",
-   "@icon": "mdi:account",
+  "switch.room_piece_1_detection_fenetre_ouverte": {
+   "@device_class": "switch",
+   "@friendly_name": "ROOM_0 Détection fenêtre ouverte",
+   "state": "on"
+  },
+  "switch.room_piece_1_evenements_imprevus": {
+   "@device_class": "switch",
+   "@friendly_name": "ROOM_0 Événements imprévus",
    "state": "off"
   },
@@ -256,4 +312,9 @@
    "@icon": "mdi:clock-outline",
    "state": "on"
+  },
+  "switch.room_piece_1_planification_adaptative": {
+   "@device_class": "switch",
+   "@friendly_name": "ROOM_0 Planification adaptative",
+   "state": "off"
   }
  },
@@ -293,6 +354,5 @@
    "@preset_mode": "prog",
    "@preset_modes": [
-    "none",
-    "activity",
+    "basic",
     "prog",
     "override"
@@ -304,7 +364,37 @@
    "state": "heat"
   },
-  "number.room_piece_2_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Température Consigne",
+  "number.room_piece_2_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. absence",
+   "@max": 18.0,
+   "@min": 7.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "15.5"
+  },
+  "number.room_piece_2_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. consigne",
+   "@max": 28.0,
+   "@min": 7.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "19.0"
+  },
+  "number.room_piece_2_temp_nuit": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. nuit",
+   "@max": 28.0,
+   "@min": 7.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "17.0"
+  },
+  "number.room_piece_2_temp_presence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. présence",
    "@max": 28.0,
    "@min": 7.0,
@@ -371,4 +461,12 @@
    "state": "OK"
   },
+  "sensor.room_piece_2_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_1 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.68"
+  },
   "sensor.room_piece_2_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -393,7 +491,18 @@
    "state": "0.0"
   },
-  "sensor.room_piece_2_mode_presence": {
-   "@friendly_name": "ROOM_1 Mode Présence",
-   "@icon": "mdi:account",
+  "sensor.room_piece_2_detection_fenetre_ouverte": {
+   "@friendly_name": "ROOM_1 Détection fenêtre ouverte",
+   "state": "on"
+  },
+  "sensor.room_piece_2_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_1 Énergie aujourd'hui",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "3.4"
+  },
+  "sensor.room_piece_2_evenements_imprevus": {
+   "@friendly_name": "ROOM_1 Événements imprévus",
    "state": "off"
   },
@@ -402,4 +511,8 @@
    "@icon": "mdi:clock-outline",
    "state": "on"
+  },
+  "sensor.room_piece_2_planification_adaptative": {
+   "@friendly_name": "ROOM_1 Planification adaptative",
+   "state": "off"
   },
   "sensor.room_piece_2_room": {
@@ -409,7 +522,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_2_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Température Thermostat Z1",
+  "sensor.room_piece_2_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -427,8 +540,12 @@
    "state": "off"
   },
-  "switch.room_piece_2_mode_presence": {
-   "@device_class": "switch",
-   "@friendly_name": "ROOM_1 Mode Présence",
-   "@icon": "mdi:account",
+  "switch.room_piece_2_detection_fenetre_ouverte": {
+   "@device_class": "switch",
+   "@friendly_name": "ROOM_1 Détection fenêtre ouverte",
+   "state": "on"
+  },
+  "switch.room_piece_2_evenements_imprevus": {
+   "@device_class": "switch",
+   "@friendly_name": "ROOM_1 Événements imprévus",
    "state": "off"
   },
@@ -438,4 +555,9 @@
    "@icon": "mdi:clock-outline",
    "state": "on"
+  },
+  "switch.room_piece_2_planification_adaptative": {
+   "@device_class": "switch",
+   "@friendly_name": "ROOM_1 Planification adaptative",
+   "state": "off"
   }
  },
```

### riva

Pages : `riva_5_0750w_blc_bri-bis.png`, `riva_5_0750w_blc_bri.png`

```diff
--- before
+++ after
@@ -56,7 +56,7 @@
    "state": "2026-12-26T15:00:00+00:00"
   },
-  "number.riva_5_0750w_blc_bri_temperature_absence_2": {
+  "number.riva_5_0750w_blc_bri_temp_absence_2": {
    "@device_class": "temperature",
-   "@friendly_name": "RIVA 5 0750W BLC BRI  Température Absence",
+   "@friendly_name": "RIVA 5 0750W BLC BRI  Temp. absence",
    "@max": 28.0,
    "@min": 7.0,
@@ -66,7 +66,7 @@
    "state": "7.0"
   },
-  "number.riva_5_0750w_blc_bri_temperature_consigne_2": {
+  "number.riva_5_0750w_blc_bri_temp_consigne_2": {
    "@device_class": "temperature",
-   "@friendly_name": "RIVA 5 0750W BLC BRI  Température Consigne",
+   "@friendly_name": "RIVA 5 0750W BLC BRI  Temp. consigne",
    "@max": 28.0,
    "@min": 7.0,
@@ -207,7 +207,7 @@
    "state": "-47.0"
   },
-  "sensor.riva_5_0750w_blc_bri_temperature_thermostat_z1_2": {
+  "sensor.riva_5_0750w_blc_bri_temp_thermostat_z1_2": {
    "@device_class": "temperature",
-   "@friendly_name": "RIVA 5 0750W BLC BRI  Température Thermostat Z1",
+   "@friendly_name": "RIVA 5 0750W BLC BRI  Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -305,7 +305,7 @@
    "state": "2026-12-26T15:00:00+00:00"
   },
-  "number.riva_5_0750w_blc_bri_temperature_absence": {
+  "number.riva_5_0750w_blc_bri_temp_absence": {
    "@device_class": "temperature",
-   "@friendly_name": "RIVA 5 0750W BLC BRI  Température Absence",
+   "@friendly_name": "RIVA 5 0750W BLC BRI  Temp. absence",
    "@max": 28.0,
    "@min": 7.0,
@@ -315,7 +315,7 @@
    "state": "7.0"
   },
-  "number.riva_5_0750w_blc_bri_temperature_consigne": {
+  "number.riva_5_0750w_blc_bri_temp_consigne": {
    "@device_class": "temperature",
-   "@friendly_name": "RIVA 5 0750W BLC BRI  Température Consigne",
+   "@friendly_name": "RIVA 5 0750W BLC BRI  Temp. consigne",
    "@max": 28.0,
    "@min": 7.0,
@@ -456,7 +456,7 @@
    "state": "-36.0"
   },
-  "sensor.riva_5_0750w_blc_bri_temperature_thermostat_z1": {
+  "sensor.riva_5_0750w_blc_bri_temp_thermostat_z1": {
    "@device_class": "temperature",
-   "@friendly_name": "RIVA 5 0750W BLC BRI  Température Thermostat Z1",
+   "@friendly_name": "RIVA 5 0750W BLC BRI  Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

### alfea_s

Pages : `alfea_excellia_s.png`, `generator_0_default.png`, `room_0.png`, `tesc_0_default.png`, `tesc_1_default.png`

```diff
--- before
+++ after
@@ -21,7 +21,7 @@
    "state": "unknown"
   },
-  "number.alfea_excellia_s_temperature_absence": {
-   "@device_class": "temperature",
-   "@friendly_name": "ALFEA EXCELLIA S Température Absence",
+  "number.alfea_excellia_s_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ALFEA EXCELLIA S Temp. absence",
    "@max": 60.0,
    "@min": 0,
@@ -96,14 +96,14 @@
    "state": "-28.0"
   },
-  "sensor.alfea_excellia_s_temperature_chaudiere": {
-   "@device_class": "temperature",
-   "@friendly_name": "ALFEA EXCELLIA S Température Chaudière",
+  "sensor.alfea_excellia_s_temp_chaudiere": {
+   "@device_class": "temperature",
+   "@friendly_name": "ALFEA EXCELLIA S Temp. chaudière",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
    "state": "23.07"
   },
-  "sensor.alfea_excellia_s_temperature_exterieure": {
-   "@device_class": "temperature",
-   "@friendly_name": "ALFEA EXCELLIA S Température Extérieure",
+  "sensor.alfea_excellia_s_temp_exterieure": {
+   "@device_class": "temperature",
+   "@friendly_name": "ALFEA EXCELLIA S Temp. extérieure",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -166,14 +166,14 @@
    "state": "1.22"
   },
-  "sensor.generator_temperature_chaudiere": {
-   "@device_class": "temperature",
-   "@friendly_name": "GENERATOR_0 DEFAULT Température Chaudière",
+  "sensor.generator_temp_chaudiere": {
+   "@device_class": "temperature",
+   "@friendly_name": "GENERATOR_0 DEFAULT Temp. chaudière",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
    "state": "23.07"
   },
-  "sensor.generator_temperature_echappement": {
-   "@device_class": "temperature",
-   "@friendly_name": "GENERATOR_0 DEFAULT Température Échappement",
+  "sensor.generator_temp_echappement": {
+   "@device_class": "temperature",
+   "@friendly_name": "GENERATOR_0 DEFAULT Temp. échappement",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -237,7 +237,7 @@
    "state": "off"
   },
-  "number.heating_circuit_piece_1_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Consigne",
+  "number.heating_circuit_piece_1_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. consigne",
    "@max": 35.0,
    "@min": 10.0,
@@ -247,7 +247,7 @@
    "state": "21.0"
   },
-  "number.heating_circuit_piece_1_temperature_consigne_cool": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Consigne Cool",
+  "number.heating_circuit_piece_1_temp_consigne_cool": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. consigne cool",
    "@max": 35.0,
    "@min": 10.0,
@@ -346,7 +346,7 @@
    "state": "on"
   },
-  "sensor.heating_circuit_piece_1_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Thermostat Z1",
+  "sensor.heating_circuit_piece_1_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -392,14 +392,14 @@
    "state": "<now>"
   },
-  "sensor.water_circuit_piece_1_temperature_chaudiere": {
-   "@device_class": "temperature",
-   "@friendly_name": "TESC_0 DEFAULT Température Chaudière",
+  "sensor.water_circuit_piece_1_temp_chaudiere": {
+   "@device_class": "temperature",
+   "@friendly_name": "TESC_0 DEFAULT Temp. chaudière",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
    "state": "23.07"
   },
-  "sensor.water_circuit_piece_1_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "TESC_0 DEFAULT Température Consigne",
+  "sensor.water_circuit_piece_1_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "TESC_0 DEFAULT Temp. consigne",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -428,14 +428,14 @@
    "state": "<now>"
   },
-  "sensor.water_circuit_piece_2_temperature_chaudiere": {
-   "@device_class": "temperature",
-   "@friendly_name": "TESC_1 DEFAULT Température Chaudière",
+  "sensor.water_circuit_piece_2_temp_chaudiere": {
+   "@device_class": "temperature",
+   "@friendly_name": "TESC_1 DEFAULT Temp. chaudière",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
    "state": "22.28"
   },
-  "sensor.water_circuit_piece_2_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "TESC_1 DEFAULT Température Consigne",
+  "sensor.water_circuit_piece_2_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "TESC_1 DEFAULT Temp. consigne",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

### alfea_duo

Pages : `atlanticpassapcheatpump.png`

```diff
--- before
+++ after
@@ -324,7 +324,7 @@
    "state": "10236.0"
   },
-  "sensor.atlanticpassapcheatpump_temperature_exterieure": {
-   "@device_class": "temperature",
-   "@friendly_name": "AtlanticPassAPCHeatPump Température extérieure",
+  "sensor.atlanticpassapcheatpump_temp_exterieure": {
+   "@device_class": "temperature",
+   "@friendly_name": "AtlanticPassAPCHeatPump Temp. extérieure",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

### alfea_extensa

Pages : `atlanticpassapcheatpump.png`

```diff
--- before
+++ after
@@ -248,7 +248,7 @@
    "state": "8093.0"
   },
-  "sensor.atlanticpassapcheatpump_temperature_exterieure": {
-   "@device_class": "temperature",
-   "@friendly_name": "AtlanticPassAPCHeatPump Température extérieure",
+  "sensor.atlanticpassapcheatpump_temp_exterieure": {
+   "@device_class": "temperature",
+   "@friendly_name": "AtlanticPassAPCHeatPump Temp. extérieure",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

### naema

Pages : `atlanticelectricaltoweldryer.png`

```diff
--- before
+++ after
@@ -25,14 +25,14 @@
    "state": "5.0"
   },
-  "sensor.atlanticelectricaltoweldryer_temperature_exterieure": {
-   "@device_class": "temperature",
-   "@friendly_name": "AtlanticElectricalTowelDryer Température extérieure",
+  "sensor.atlanticelectricaltoweldryer_temp_exterieure": {
+   "@device_class": "temperature",
+   "@friendly_name": "AtlanticElectricalTowelDryer Temp. extérieure",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
    "state": "0.0"
   },
-  "sensor.atlanticelectricaltoweldryer_temperature_exterieure_2": {
-   "@device_class": "temperature",
-   "@friendly_name": "AtlanticElectricalTowelDryer Température extérieure",
+  "sensor.atlanticelectricaltoweldryer_temp_exterieure_2": {
+   "@device_class": "temperature",
+   "@friendly_name": "AtlanticElectricalTowelDryer Temp. extérieure",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

### duralis

Pages : `water_heater.png`

```diff
--- before
+++ after
@@ -115,7 +115,7 @@
    "state": "50.0"
   },
-  "sensor.duralis_connect_aci_hyb_vm_150l_2200m_consigne_temperature_boost": {
+  "sensor.duralis_connect_aci_hyb_vm_150l_2200m_consigne_temp_boost": {
    "@device_class": "temperature",
-   "@friendly_name": "WATER_HEATER Consigne Température Boost",
+   "@friendly_name": "WATER_HEATER Consigne temp. boost",
    "@icon": "mdi:thermometer-high",
    "@state_class": "measurement",
```

### calypso

Pages : `calypso_split_vs_270l.png`, `cozybox.png`, `room_0--climate_room_piece_1_piece.png`, `room_0.png`, `room_1--climate_room_piece_2_piece.png`, `room_1.png`, `room_2--climate_room_piece_3_piece.png`, `room_2.png`, `room_3--climate_room_piece_4_piece.png`, `room_3.png`

```diff
--- before
+++ after
@@ -21,7 +21,7 @@
    "state": "unknown"
   },
-  "number.calypso_split_vs_270l_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "Calypso SPLIT VS 270L Température Consigne",
+  "number.calypso_split_vs_270l_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "Calypso SPLIT VS 270L Temp. consigne",
    "@max": 55.0,
    "@min": 50.0,
@@ -93,7 +93,7 @@
    "state": "50.0"
   },
-  "sensor.calypso_split_vs_270l_consigne_temperature_boost": {
-   "@device_class": "temperature",
-   "@friendly_name": "Calypso SPLIT VS 270L Consigne Température Boost",
+  "sensor.calypso_split_vs_270l_consigne_temp_boost": {
+   "@device_class": "temperature",
+   "@friendly_name": "Calypso SPLIT VS 270L Consigne temp. boost",
    "@icon": "mdi:thermometer-high",
    "@state_class": "measurement",
@@ -154,7 +154,7 @@
    "state": "off"
   },
-  "sensor.calypso_split_vs_270l_limite_de_temperature_d_eau": {
-   "@device_class": "temperature",
-   "@friendly_name": "Calypso SPLIT VS 270L Limite de température d'eau",
+  "sensor.calypso_split_vs_270l_limite_de_temp_d_eau": {
+   "@device_class": "temperature",
+   "@friendly_name": "Calypso SPLIT VS 270L Limite de temp. d'eau",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -202,21 +202,21 @@
    "state": "off"
   },
-  "sensor.calypso_split_vs_270l_temperature_bas_reservoir": {
-   "@device_class": "temperature",
-   "@friendly_name": "Calypso SPLIT VS 270L Température Bas Réservoir",
+  "sensor.calypso_split_vs_270l_temp_bas_reservoir": {
+   "@device_class": "temperature",
+   "@friendly_name": "Calypso SPLIT VS 270L Temp. bas réservoir",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
    "state": "48.5"
   },
-  "sensor.calypso_split_vs_270l_temperature_eau_chaude_absence": {
-   "@device_class": "temperature",
-   "@friendly_name": "Calypso SPLIT VS 270L Température eau chaude absence",
+  "sensor.calypso_split_vs_270l_temp_eau_chaude_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "Calypso SPLIT VS 270L Temp. eau chaude absence",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
    "state": "20.0"
   },
-  "sensor.calypso_split_vs_270l_temperature_eau_froide": {
-   "@device_class": "temperature",
-   "@friendly_name": "Calypso SPLIT VS 270L Température eau froide",
+  "sensor.calypso_split_vs_270l_temp_eau_froide": {
+   "@device_class": "temperature",
+   "@friendly_name": "Calypso SPLIT VS 270L Temp. eau froide",
    "@icon": "mdi:coolant-temperature",
    "@state_class": "measurement",
@@ -224,21 +224,21 @@
    "state": "25.0"
   },
-  "sensor.calypso_split_vs_270l_temperature_haut_reservoir": {
-   "@device_class": "temperature",
-   "@friendly_name": "Calypso SPLIT VS 270L Température Haut Réservoir",
+  "sensor.calypso_split_vs_270l_temp_haut_reservoir": {
+   "@device_class": "temperature",
+   "@friendly_name": "Calypso SPLIT VS 270L Temp. haut réservoir",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
    "state": "48.54"
   },
-  "sensor.calypso_split_vs_270l_temperature_milieu_reservoir": {
-   "@device_class": "temperature",
-   "@friendly_name": "Calypso SPLIT VS 270L Température Milieu Réservoir",
+  "sensor.calypso_split_vs_270l_temp_milieu_reservoir": {
+   "@device_class": "temperature",
+   "@friendly_name": "Calypso SPLIT VS 270L Temp. milieu réservoir",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
    "state": "49.8"
   },
-  "sensor.calypso_split_vs_270l_temperature_moyenne_reservoir": {
-   "@device_class": "temperature",
-   "@friendly_name": "Calypso SPLIT VS 270L Température Moyenne Réservoir",
+  "sensor.calypso_split_vs_270l_temp_moyenne_reservoir": {
+   "@device_class": "temperature",
+   "@friendly_name": "Calypso SPLIT VS 270L Temp. moyenne réservoir",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -491,8 +491,7 @@
    "@max_temp": 28.0,
    "@min_temp": 12.0,
-   "@preset_mode": "none",
+   "@preset_mode": "basic",
    "@preset_modes": [
-    "none",
-    "activity",
+    "basic",
     "prog",
     "override"
@@ -504,7 +503,37 @@
    "state": "heat"
   },
-  "number.room_piece_1_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Consigne",
+  "number.room_piece_1_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. absence",
+   "@max": 18.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "15.5"
+  },
+  "number.room_piece_1_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. consigne",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "19.0"
+  },
+  "number.room_piece_1_temp_nuit": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. nuit",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "17.0"
+  },
+  "number.room_piece_1_temp_presence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. présence",
    "@max": 28.0,
    "@min": 12.0,
@@ -593,9 +622,4 @@
    "state": "off"
   },
-  "sensor.room_piece_1_mode_presence": {
-   "@friendly_name": "ROOM_0 Mode Présence",
-   "@icon": "mdi:account",
-   "state": "off"
-  },
   "sensor.room_piece_1_mode_prog": {
    "@friendly_name": "ROOM_0 Mode Prog",
@@ -609,7 +633,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_1_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Thermostat Z1",
+  "sensor.room_piece_1_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -625,10 +649,4 @@
    "@friendly_name": "ROOM_0 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "switch.room_piece_1_mode_presence": {
-   "@device_class": "switch",
-   "@friendly_name": "ROOM_0 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -673,8 +691,7 @@
    "@max_temp": 28.0,
    "@min_temp": 12.0,
-   "@preset_mode": "none",
+   "@preset_mode": "basic",
    "@preset_modes": [
-    "none",
-    "activity",
+    "basic",
     "prog",
     "override"
@@ -686,7 +703,17 @@
    "state": "off"
   },
-  "number.room_piece_2_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Température Consigne",
+  "number.room_piece_2_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. absence",
+   "@max": 18.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "15.5"
+  },
+  "number.room_piece_2_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. consigne",
    "@max": 28.0,
    "@min": 12.0,
@@ -695,4 +722,24 @@
    "@unit_of_measurement": "°C",
    "state": "19.5"
+  },
+  "number.room_piece_2_temp_nuit": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. nuit",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "17.0"
+  },
+  "number.room_piece_2_temp_presence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. présence",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "19.0"
   },
   "select.room_piece_2_derogation_duree_z1": {
@@ -775,9 +822,4 @@
    "state": "off"
   },
-  "sensor.room_piece_2_mode_presence": {
-   "@friendly_name": "ROOM_1 Mode Présence",
-   "@icon": "mdi:account",
-   "state": "off"
-  },
   "sensor.room_piece_2_mode_prog": {
    "@friendly_name": "ROOM_1 Mode Prog",
@@ -791,7 +833,7 @@
    "state": "off"
   },
-  "sensor.room_piece_2_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Température Thermostat Z1",
+  "sensor.room_piece_2_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -807,10 +849,4 @@
    "@friendly_name": "ROOM_1 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "switch.room_piece_2_mode_presence": {
-   "@device_class": "switch",
-   "@friendly_name": "ROOM_1 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -855,8 +891,7 @@
    "@max_temp": 28.0,
    "@min_temp": 12.0,
-   "@preset_mode": "none",
+   "@preset_mode": "basic",
    "@preset_modes": [
-    "none",
-    "activity",
+    "basic",
     "prog",
     "override"
@@ -868,7 +903,37 @@
    "state": "off"
   },
-  "number.room_piece_3_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_2 Température Consigne",
+  "number.room_piece_3_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_2 Temp. absence",
+   "@max": 18.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "15.5"
+  },
+  "number.room_piece_3_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_2 Temp. consigne",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "19.0"
+  },
+  "number.room_piece_3_temp_nuit": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_2 Temp. nuit",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "17.0"
+  },
+  "number.room_piece_3_temp_presence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_2 Temp. présence",
    "@max": 28.0,
    "@min": 12.0,
@@ -957,9 +1022,4 @@
    "state": "on"
   },
-  "sensor.room_piece_3_mode_presence": {
-   "@friendly_name": "ROOM_2 Mode Présence",
-   "@icon": "mdi:account",
-   "state": "off"
-  },
   "sensor.room_piece_3_mode_prog": {
    "@friendly_name": "ROOM_2 Mode Prog",
@@ -973,7 +1033,7 @@
    "state": "off"
   },
-  "sensor.room_piece_3_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_2 Température Thermostat Z1",
+  "sensor.room_piece_3_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_2 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -990,10 +1050,4 @@
    "@icon": "mdi:heat-wave",
    "state": "on"
-  },
-  "switch.room_piece_3_mode_presence": {
-   "@device_class": "switch",
-   "@friendly_name": "ROOM_2 Mode Présence",
-   "@icon": "mdi:account",
-   "state": "off"
   },
   "switch.room_piece_3_mode_prog": {
@@ -1037,8 +1091,7 @@
    "@max_temp": 28.0,
    "@min_temp": 12.0,
-   "@preset_mode": "none",
+   "@preset_mode": "basic",
    "@preset_modes": [
-    "none",
-    "activity",
+    "basic",
     "prog",
     "override"
@@ -1050,7 +1103,17 @@
    "state": "off"
   },
-  "number.room_piece_4_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_3 Température Consigne",
+  "number.room_piece_4_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_3 Temp. absence",
+   "@max": 18.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "15.5"
+  },
+  "number.room_piece_4_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_3 Temp. consigne",
    "@max": 28.0,
    "@min": 12.0,
@@ -1059,4 +1122,24 @@
    "@unit_of_measurement": "°C",
    "state": "15.5"
+  },
+  "number.room_piece_4_temp_nuit": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_3 Temp. nuit",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "17.0"
+  },
+  "number.room_piece_4_temp_presence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_3 Temp. présence",
+   "@max": 28.0,
+   "@min": 12.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "19.0"
   },
   "select.room_piece_4_derogation_duree_z1": {
@@ -1134,13 +1217,12 @@
    "state": "0.0"
   },
+  "sensor.room_piece_4_detection_fenetre_ouverte": {
+   "@friendly_name": "ROOM_3 Détection fenêtre ouverte",
+   "state": "on"
+  },
   "sensor.room_piece_4_mode_boost": {
    "@friendly_name": "ROOM_3 Mode Boost",
    "@icon": "mdi:heat-wave",
    "state": "on"
-  },
-  "sensor.room_piece_4_mode_presence": {
-   "@friendly_name": "ROOM_3 Mode Présence",
-   "@icon": "mdi:account",
-   "state": "off"
   },
   "sensor.room_piece_4_mode_prog": {
@@ -1155,7 +1237,7 @@
    "state": "off"
   },
-  "sensor.room_piece_4_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_3 Température Thermostat Z1",
+  "sensor.room_piece_4_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_3 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -1167,4 +1249,9 @@
    "state": "Pièce 4"
   },
+  "switch.room_piece_4_detection_fenetre_ouverte": {
+   "@device_class": "switch",
+   "@friendly_name": "ROOM_3 Détection fenêtre ouverte",
+   "state": "on"
+  },
   "switch.room_piece_4_mode_boost": {
    "@device_class": "switch",
@@ -1173,10 +1260,4 @@
    "state": "on"
   },
-  "switch.room_piece_4_mode_presence": {
-   "@device_class": "switch",
-   "@friendly_name": "ROOM_3 Mode Présence",
-   "@icon": "mdi:account",
-   "state": "off"
-  },
   "switch.room_piece_4_mode_prog": {
    "@device_class": "switch",
```

### thermostat

Pages : `cozybox.png`, `room_0.png`

```diff
--- before
+++ after
@@ -111,6 +111,5 @@
    "@preset_mode": "prog",
    "@preset_modes": [
-    "none",
-    "activity",
+    "basic",
     "prog",
     "override"
@@ -122,7 +121,37 @@
    "state": "heat"
   },
-  "number.room_piece_1_temperature_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Consigne",
+  "number.room_piece_1_temp_absence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. absence",
+   "@max": 19.0,
+   "@min": 7.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "18.0"
+  },
+  "number.room_piece_1_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. consigne",
+   "@max": 28.0,
+   "@min": 7.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "20.0"
+  },
+  "number.room_piece_1_temp_nuit": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. nuit",
+   "@max": 28.0,
+   "@min": 7.0,
+   "@mode": "auto",
+   "@step": 0.5,
+   "@unit_of_measurement": "°C",
+   "state": "18.0"
+  },
+  "number.room_piece_1_temp_presence": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. présence",
    "@max": 28.0,
    "@min": 7.0,
@@ -184,4 +213,12 @@
    "state": "OK"
   },
+  "sensor.room_piece_1_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_0 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "2.28"
+  },
   "sensor.room_piece_1_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -206,12 +243,19 @@
    "state": "0.0"
   },
+  "sensor.room_piece_1_detection_fenetre_ouverte": {
+   "@friendly_name": "ROOM_0 Détection fenêtre ouverte",
+   "state": "on"
+  },
+  "sensor.room_piece_1_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_0 Énergie aujourd'hui",
+   "@last_reset": "2026-12-12T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "11.32"
+  },
   "sensor.room_piece_1_mode_boost": {
    "@friendly_name": "ROOM_0 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "sensor.room_piece_1_mode_presence": {
-   "@friendly_name": "ROOM_0 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
@@ -227,7 +271,7 @@
    "state": "heat"
   },
-  "sensor.room_piece_1_temperature_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Température Thermostat Z1",
+  "sensor.room_piece_1_temp_thermostat_z1": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. thermostat Z1",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -239,14 +283,13 @@
    "state": "Pièce 1"
   },
+  "switch.room_piece_1_detection_fenetre_ouverte": {
+   "@device_class": "switch",
+   "@friendly_name": "ROOM_0 Détection fenêtre ouverte",
+   "state": "on"
+  },
   "switch.room_piece_1_mode_boost": {
    "@device_class": "switch",
    "@friendly_name": "ROOM_0 Mode Boost",
    "@icon": "mdi:heat-wave",
-   "state": "off"
-  },
-  "switch.room_piece_1_mode_presence": {
-   "@device_class": "switch",
-   "@friendly_name": "ROOM_0 Mode Présence",
-   "@icon": "mdi:account",
    "state": "off"
   },
```
