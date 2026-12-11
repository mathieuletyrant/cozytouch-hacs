## Device families, before and after

Integration at `e9c121a` (before) against `d8af90e` (after), Home Assistant 2026.11.1, fake cloud.

| Family | What it is | Pages | Verdict |
| ------ | ---------- | ----- | ------- |
| `navizone` | HUB Navizone (1758) and three ducted rooms (557-559), the maintainer's own | 7 | identical |
| `takao` | Hub IO Atlantic (2449) and three Takao M2 split rooms, issue #246 | 7 | identical |
| `murao` | Hub IO Atlantic (2449) and two Murao Access split rooms, issue #224 | 5 | identical |
| `sauter_radiators` | Hub IO Sauter (2447) and ten rooms of Sauter radiators (Malao, Ipala, Alutu), issue #237 | 22 | **changed** : 9 page(s), states |
| `divali_neo` | HUB Atlantic Cozytouch (1457) and two rooms of Divali Neo radiators on the lifestyle program, a consumption series per room, issue #291 | 6 | **changed** : 3 page(s), states |
| `riva` | Two Thermor Riva 5 radiators (1560) on their own, issue #233 | 4 | identical |
| `alfea_s` | Alfea Excellia S heat pump (1691), water circuits and room, issue #110 | 6 | identical |
| `alfea_duo` | Alfea Excellia Duo AI (73) over Overkiz : heat pump, tank, heating and cooling zone, issue #229 | 6 | identical |
| `alfea_extensa` | PassAPC heat pump and zone over Overkiz, on an account with no Magellan device, a tester's dump | 4 | identical |
| `naema` | Naema 2 Duo 35 boiler (64), tank and zone, and a towel dryer, over Overkiz, issue #252 | 6 | identical |
| `duralis` | Atlantic Duralis ACI HYB water heater (393) with consumption, synthetic | 2 | identical |
| `calypso` | Calypso Split thermodynamic water heater (1369) beside a Hub IO Sauter, issue #68 | 12 | identical |
| `thermostat` | CozyBox (2449), a room (557) holding an occupancy program and its connected thermostat (1505), issue #278 | 4 | **changed** : 2 page(s), states |

### sauter_radiators

Pages : `cozybox.png`, `room_1.png`, `room_2.png`, `room_3.png`, `room_4.png`, `room_6.png`, `room_7.png`, `room_8.png`, `room_9.png`

```diff
--- before
+++ after
@@ -422,4 +422,12 @@
    "state": "30_13_0_3_0"
   },
+  "sensor.room_piece_2_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_1 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.17"
+  },
   "sensor.room_piece_2_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -443,4 +451,30 @@
    "@unit_of_measurement": "min",
    "state": "0.0"
+  },
+  "sensor.room_piece_2_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_1 Énergie aujourd'hui",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "1.13"
+  },
+  "sensor.room_piece_2_energie_heures_creuses_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_1 Énergie heures creuses aujourd'hui",
+   "@icon": "mdi:weather-night",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.24"
+  },
+  "sensor.room_piece_2_energie_heures_pleines_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_1 Énergie heures pleines aujourd'hui",
+   "@icon": "mdi:weather-sunny",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.89"
   },
   "sensor.room_piece_2_evenements_imprevus": {
@@ -631,4 +665,12 @@
    "state": "30_13_0_3_0"
   },
+  "sensor.room_piece_3_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_2 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.38"
+  },
   "sensor.room_piece_3_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -652,4 +694,30 @@
    "@unit_of_measurement": "min",
    "state": "0.0"
+  },
+  "sensor.room_piece_3_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_2 Énergie aujourd'hui",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "2.52"
+  },
+  "sensor.room_piece_3_energie_heures_creuses_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_2 Énergie heures creuses aujourd'hui",
+   "@icon": "mdi:weather-night",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.62"
+  },
+  "sensor.room_piece_3_energie_heures_pleines_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_2 Énergie heures pleines aujourd'hui",
+   "@icon": "mdi:weather-sunny",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "1.9"
   },
   "sensor.room_piece_3_evenements_imprevus": {
@@ -840,4 +908,12 @@
    "state": "30_13_0_3_0"
   },
+  "sensor.room_piece_4_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_3 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.46"
+  },
   "sensor.room_piece_4_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -861,4 +937,30 @@
    "@unit_of_measurement": "min",
    "state": "0.0"
+  },
+  "sensor.room_piece_4_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_3 Énergie aujourd'hui",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "3.51"
+  },
+  "sensor.room_piece_4_energie_heures_creuses_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_3 Énergie heures creuses aujourd'hui",
+   "@icon": "mdi:weather-night",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "2.55"
+  },
+  "sensor.room_piece_4_energie_heures_pleines_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_3 Énergie heures pleines aujourd'hui",
+   "@icon": "mdi:weather-sunny",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.96"
   },
   "sensor.room_piece_4_mode_boost": {
@@ -1040,4 +1142,12 @@
    "state": "30_13_0_3_0"
   },
+  "sensor.room_piece_5_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_4 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.21"
+  },
   "sensor.room_piece_5_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -1061,4 +1171,30 @@
    "@unit_of_measurement": "min",
    "state": "0.0"
+  },
+  "sensor.room_piece_5_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_4 Énergie aujourd'hui",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "1.49"
+  },
+  "sensor.room_piece_5_energie_heures_creuses_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_4 Énergie heures creuses aujourd'hui",
+   "@icon": "mdi:weather-night",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.57"
+  },
+  "sensor.room_piece_5_energie_heures_pleines_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_4 Énergie heures pleines aujourd'hui",
+   "@icon": "mdi:weather-sunny",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.92"
   },
   "sensor.room_piece_5_mode_boost": {
@@ -1440,4 +1576,12 @@
    "state": "30_13_0_3_0"
   },
+  "sensor.room_piece_7_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_6 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-01T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.15"
+  },
   "sensor.room_piece_7_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -1461,4 +1605,30 @@
    "@unit_of_measurement": "min",
    "state": "117.0"
+  },
+  "sensor.room_piece_7_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_6 Énergie aujourd'hui",
+   "@last_reset": "2026-12-01T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "1.11"
+  },
+  "sensor.room_piece_7_energie_heures_creuses_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_6 Énergie heures creuses aujourd'hui",
+   "@icon": "mdi:weather-night",
+   "@last_reset": "2026-12-01T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.45"
+  },
+  "sensor.room_piece_7_energie_heures_pleines_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_6 Énergie heures pleines aujourd'hui",
+   "@icon": "mdi:weather-sunny",
+   "@last_reset": "2026-12-01T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.66"
   },
   "sensor.room_piece_7_mode_boost": {
@@ -1640,4 +1810,12 @@
    "state": "30_13_0_3_0"
   },
+  "sensor.room_piece_8_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_7 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-08T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.19"
+  },
   "sensor.room_piece_8_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -1661,4 +1839,30 @@
    "@unit_of_measurement": "min",
    "state": "0.0"
+  },
+  "sensor.room_piece_8_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_7 Énergie aujourd'hui",
+   "@last_reset": "2026-12-08T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "1.24"
+  },
+  "sensor.room_piece_8_energie_heures_creuses_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_7 Énergie heures creuses aujourd'hui",
+   "@icon": "mdi:weather-night",
+   "@last_reset": "2026-12-08T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.25"
+  },
+  "sensor.room_piece_8_energie_heures_pleines_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_7 Énergie heures pleines aujourd'hui",
+   "@icon": "mdi:weather-sunny",
+   "@last_reset": "2026-12-08T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.99"
   },
   "sensor.room_piece_8_mode_boost": {
@@ -1840,4 +2044,12 @@
    "state": "30_13_0_3_0"
   },
+  "sensor.room_piece_9_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_8 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-08T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.12"
+  },
   "sensor.room_piece_9_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -1861,4 +2073,30 @@
    "@unit_of_measurement": "min",
    "state": "0.0"
+  },
+  "sensor.room_piece_9_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_8 Énergie aujourd'hui",
+   "@last_reset": "2026-12-08T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.99"
+  },
+  "sensor.room_piece_9_energie_heures_creuses_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_8 Énergie heures creuses aujourd'hui",
+   "@icon": "mdi:weather-night",
+   "@last_reset": "2026-12-08T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0.99"
+  },
+  "sensor.room_piece_9_energie_heures_pleines_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_8 Énergie heures pleines aujourd'hui",
+   "@icon": "mdi:weather-sunny",
+   "@last_reset": "2026-12-08T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "0"
   },
   "sensor.room_piece_9_mode_boost": {
@@ -2040,4 +2278,12 @@
    "state": "30_13_0_3_0"
   },
+  "sensor.room_piece_10_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_9 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-08T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.59"
+  },
   "sensor.room_piece_10_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -2061,4 +2307,30 @@
    "@unit_of_measurement": "min",
    "state": "0.0"
+  },
+  "sensor.room_piece_10_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_9 Énergie aujourd'hui",
+   "@last_reset": "2026-12-08T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "4.21"
+  },
+  "sensor.room_piece_10_energie_heures_creuses_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_9 Énergie heures creuses aujourd'hui",
+   "@icon": "mdi:weather-night",
+   "@last_reset": "2026-12-08T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "2.15"
+  },
+  "sensor.room_piece_10_energie_heures_pleines_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_9 Énergie heures pleines aujourd'hui",
+   "@icon": "mdi:weather-sunny",
+   "@last_reset": "2026-12-08T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "2.06"
   },
   "sensor.room_piece_10_evenements_imprevus": {
```

### divali_neo

Pages : `hub_cozytouch.png`, `room_0.png`, `room_1.png`

```diff
--- before
+++ after
@@ -218,4 +218,12 @@
    "state": "OK"
   },
+  "sensor.room_piece_1_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_0 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "2.78"
+  },
   "sensor.room_piece_1_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -243,4 +251,12 @@
    "@friendly_name": "ROOM_0 Détection fenêtre ouverte",
    "state": "on"
+  },
+  "sensor.room_piece_1_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_0 Énergie aujourd'hui",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "13.77"
   },
   "sensor.room_piece_1_evenements_imprevus": {
@@ -445,4 +461,12 @@
    "state": "OK"
   },
+  "sensor.room_piece_2_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_1 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "0.68"
+  },
   "sensor.room_piece_2_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -470,4 +494,12 @@
    "@friendly_name": "ROOM_1 Détection fenêtre ouverte",
    "state": "on"
+  },
+  "sensor.room_piece_2_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_1 Énergie aujourd'hui",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "3.4"
   },
   "sensor.room_piece_2_evenements_imprevus": {
```

### thermostat

Pages : `cozybox.png`, `room_0.png`

```diff
--- before
+++ after
@@ -213,4 +213,12 @@
    "state": "OK"
   },
+  "sensor.room_piece_1_cout_de_l_energie_aujourd_hui": {
+   "@device_class": "monetary",
+   "@friendly_name": "ROOM_0 Coût de l'énergie aujourd'hui",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "EUR",
+   "state": "2.28"
+  },
   "sensor.room_piece_1_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -238,4 +246,12 @@
    "@friendly_name": "ROOM_0 Détection fenêtre ouverte",
    "state": "on"
+  },
+  "sensor.room_piece_1_energie_aujourd_hui": {
+   "@device_class": "energy",
+   "@friendly_name": "ROOM_0 Énergie aujourd'hui",
+   "@last_reset": "2026-12-11T00:00:00+00:00",
+   "@state_class": "total",
+   "@unit_of_measurement": "kWh",
+   "state": "11.32"
   },
   "sensor.room_piece_1_mode_boost": {
```
