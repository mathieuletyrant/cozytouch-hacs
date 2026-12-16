## Device families, before and after

Integration at `7acbb15` (before) against `01fbbe5` (after), Home Assistant 2026.11.1, fake cloud.

| Family | Kind | What it is | Pages | Verdict |
| ------ | ---- | ---------- | ----- | ------- |
| `navizone` | Air conditioner | HUB Navizone (1758) and three ducted rooms (557-559), the maintainer's own | 7 | **changed** : 3 page(s), states |
| `takao` | Air conditioner | Hub IO Atlantic (2449) and three Takao M2 split rooms, issue #246 | 7 | **changed** : 3 page(s), states |
| `murao` | Air conditioner | Hub IO Atlantic (2449) and two Murao Access split rooms, issue #224 | 5 | **changed** : 2 page(s), states |
| `sauter_radiators` | Radiator | Hub IO Sauter (2447) and ten rooms of Sauter radiators (Malao, Ipala, Alutu), issue #237 | 22 | **changed** : 10 page(s), states |
| `divali_neo` | Radiator | HUB Atlantic Cozytouch (1457) and two rooms of Divali Neo radiators on the lifestyle program, a consumption series per room, issue #291 | 6 | **changed** : 2 page(s), states |
| `riva` | Radiator | Two Thermor Riva 5 radiators (1560) on their own, issue #233 | 4 | **changed** : 2 page(s), states |
| `alfea_s` | Heat pump | Alfea Excellia S heat pump (1691), water circuits and room, issue #110 | 6 | **changed** : 4 page(s), states |
| `extensa_s_duo` | Heat pump, hot-water tank, towel rail | Alfea Extensa S Duo heat pump (2303) over Magellan, its water circuit, room and tank (1376), and a MARAPI 2 towel rail (2416), issue #298 | 10 | **changed** : 4 page(s), states |
| `alfea_duo` | Heat pump, hot-water tank | Alfea Excellia Duo AI (73) over Overkiz : heat pump, tank, heating and cooling zone, issue #229 | 6 | identical |
| `alfea_extensa` | Heat pump | PassAPC heat pump and zone over Overkiz, on an account with no Magellan device, a tester's dump | 4 | identical |
| `naema` | Boiler, hot-water tank, towel rail | Naema 2 Duo 35 boiler (64), tank and zone, and a towel dryer, over Overkiz, issue #252 | 6 | identical |
| `pagosa` | Water heater | Sauter Pagosa 270 L thermodynamic water heater and its energy meter over Overkiz, on an account with no Magellan device | 2 | identical |
| `duralis` | Water heater | Atlantic Duralis ACI HYB water heater (393) with consumption, synthetic | 2 | identical |
| `calypso` | Water heater | Calypso Split thermodynamic water heater (1369) beside a Hub IO Sauter, issue #68 | 12 | **changed** : 5 page(s), states |
| `thermostat` | Thermostat | CozyBox (2449), a room (557) holding an occupancy program and its connected thermostat (1505), issue #278 | 4 | **changed** : 1 page(s), states |
| `naviclim` | Air conditioner | Naviclim (556), five Takao M2 rooms (557-561) and their nine units (562-570) | 19 | **changed** : 6 page(s), states |
| `doris` | Towel rail | Atlantic Doris 2000 W towel rail (1577) on its own Wi-Fi | 2 | **changed** : 1 page(s), states |
| `hybrellia` | Hybrid heat pump, hot-water tank | Hybrellia hybrid heat pump (2145, 2146) over Magellan, its room and tank (1376) | 6 | **changed** : 2 page(s), states |
| `naema_micro` | Boiler | Naema 3 Micro 25 gas boiler (1444) over Magellan | 2 | **changed** : 1 page(s), states |
| `aqueo` | Water heater | Atlantic Aqueo ACI HYB 150 L water heater (390) | 2 | **changed** : 1 page(s), states |

### navizone

Pages : `room_0.png`, `room_1.png`, `room_2.png`

<details>
<summary>States : 143 lines of diff</summary>

```diff
--- before
+++ after
@@ -164,6 +164,6 @@
    "state": "24.0"
   },
-  "select.room_chambre_parentale_derogation_duree_z1": {
-   "@friendly_name": "ROOM_0 Dérogation — durée Z1",
+  "select.room_chambre_parentale_derogation_duree": {
+   "@friendly_name": "ROOM_0 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -274,7 +274,7 @@
    "state": "off"
   },
-  "sensor.room_chambre_parentale_derogation_temps_restant_z1": {
+  "sensor.room_chambre_parentale_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_0 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_0 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -290,18 +290,18 @@
    "state": "0.0"
   },
-  "sensor.room_chambre_parentale_mode_prog": {
-   "@friendly_name": "ROOM_0 Mode Prog",
-   "@icon": "mdi:clock-outline",
-   "state": "on"
-  },
-  "sensor.room_chambre_parentale_room": {
-   "@friendly_name": "ROOM_0 room",
+  "sensor.room_chambre_parentale_mode_de_la_piece": {
+   "@friendly_name": "ROOM_0 Mode de la pièce",
    "@icon": "mdi:home-thermometer",
    "@raw": "3",
    "state": "cool"
   },
-  "sensor.room_chambre_parentale_temp_thermostat_z1": {
+  "sensor.room_chambre_parentale_mode_prog": {
+   "@friendly_name": "ROOM_0 Mode Prog",
+   "@icon": "mdi:clock-outline",
+   "state": "on"
+  },
+  "sensor.room_chambre_parentale_temp_de_la_piece": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Temp. thermostat Z1",
+   "@friendly_name": "ROOM_0 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -415,6 +415,6 @@
    "state": "24.0"
   },
-  "select.room_bureau_derogation_duree_z1": {
-   "@friendly_name": "ROOM_1 Dérogation — durée Z1",
+  "select.room_bureau_derogation_duree": {
+   "@friendly_name": "ROOM_1 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -525,7 +525,7 @@
    "state": "off"
   },
-  "sensor.room_bureau_derogation_temps_restant_z1": {
+  "sensor.room_bureau_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_1 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_1 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -541,18 +541,18 @@
    "state": "0.0"
   },
-  "sensor.room_bureau_mode_prog": {
-   "@friendly_name": "ROOM_1 Mode Prog",
-   "@icon": "mdi:clock-outline",
-   "state": "on"
-  },
-  "sensor.room_bureau_room": {
-   "@friendly_name": "ROOM_1 room",
+  "sensor.room_bureau_mode_de_la_piece": {
+   "@friendly_name": "ROOM_1 Mode de la pièce",
    "@icon": "mdi:home-thermometer",
    "@raw": "3",
    "state": "cool"
   },
-  "sensor.room_bureau_temp_thermostat_z1": {
+  "sensor.room_bureau_mode_prog": {
+   "@friendly_name": "ROOM_1 Mode Prog",
+   "@icon": "mdi:clock-outline",
+   "state": "on"
+  },
+  "sensor.room_bureau_temp_de_la_piece": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Temp. thermostat Z1",
+   "@friendly_name": "ROOM_1 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -666,6 +666,6 @@
    "state": "24.0"
   },
-  "select.room_chambre_enfant_derogation_duree_z1": {
-   "@friendly_name": "ROOM_2 Dérogation — durée Z1",
+  "select.room_chambre_enfant_derogation_duree": {
+   "@friendly_name": "ROOM_2 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -776,7 +776,7 @@
    "state": "off"
   },
-  "sensor.room_chambre_enfant_derogation_temps_restant_z1": {
+  "sensor.room_chambre_enfant_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_2 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_2 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -792,18 +792,18 @@
    "state": "0.0"
   },
-  "sensor.room_chambre_enfant_mode_prog": {
-   "@friendly_name": "ROOM_2 Mode Prog",
-   "@icon": "mdi:clock-outline",
-   "state": "on"
-  },
-  "sensor.room_chambre_enfant_room": {
-   "@friendly_name": "ROOM_2 room",
+  "sensor.room_chambre_enfant_mode_de_la_piece": {
+   "@friendly_name": "ROOM_2 Mode de la pièce",
    "@icon": "mdi:home-thermometer",
    "@raw": "3",
    "state": "cool"
   },
-  "sensor.room_chambre_enfant_temp_thermostat_z1": {
+  "sensor.room_chambre_enfant_mode_prog": {
+   "@friendly_name": "ROOM_2 Mode Prog",
+   "@icon": "mdi:clock-outline",
+   "state": "on"
+  },
+  "sensor.room_chambre_enfant_temp_de_la_piece": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_2 Temp. thermostat Z1",
+   "@friendly_name": "ROOM_2 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

</details>

### takao

Pages : `room_0.png`, `room_1.png`, `room_2.png`

<details>
<summary>States : 140 lines of diff</summary>

```diff
--- before
+++ after
@@ -182,6 +182,6 @@
    "state": "26.0"
   },
-  "select.room_piece_1_derogation_duree_z1": {
-   "@friendly_name": "ROOM_0 Dérogation — durée Z1",
+  "select.room_piece_1_derogation_duree": {
+   "@friendly_name": "ROOM_0 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -248,7 +248,7 @@
    "state": "off"
   },
-  "sensor.room_piece_1_derogation_temps_restant_z1": {
+  "sensor.room_piece_1_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_0 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_0 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -256,4 +256,10 @@
    "state": "0.0"
   },
+  "sensor.room_piece_1_mode_de_la_piece": {
+   "@friendly_name": "ROOM_0 Mode de la pièce",
+   "@icon": "mdi:home-thermometer",
+   "@raw": "4",
+   "state": "heat"
+  },
   "sensor.room_piece_1_mode_eco": {
    "@friendly_name": "ROOM_0 Mode Eco",
@@ -281,13 +287,7 @@
    "state": "off"
   },
-  "sensor.room_piece_1_room": {
-   "@friendly_name": "ROOM_0 room",
-   "@icon": "mdi:home-thermometer",
-   "@raw": "4",
-   "state": "heat"
-  },
-  "sensor.room_piece_1_temp_thermostat_z1": {
+  "sensor.room_piece_1_temp_de_la_piece": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Temp. thermostat Z1",
+   "@friendly_name": "ROOM_0 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -432,6 +432,6 @@
    "state": "20.0"
   },
-  "select.room_piece_3_derogation_duree_z1": {
-   "@friendly_name": "ROOM_1 Dérogation — durée Z1",
+  "select.room_piece_3_derogation_duree": {
+   "@friendly_name": "ROOM_1 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -498,7 +498,7 @@
    "state": "off"
   },
-  "sensor.room_piece_3_derogation_temps_restant_z1": {
+  "sensor.room_piece_3_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_1 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_1 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -506,4 +506,10 @@
    "state": "0.0"
   },
+  "sensor.room_piece_3_mode_de_la_piece": {
+   "@friendly_name": "ROOM_1 Mode de la pièce",
+   "@icon": "mdi:home-thermometer",
+   "@raw": "0",
+   "state": "off"
+  },
   "sensor.room_piece_3_mode_eco": {
    "@friendly_name": "ROOM_1 Mode Eco",
@@ -531,13 +537,7 @@
    "state": "off"
   },
-  "sensor.room_piece_3_room": {
-   "@friendly_name": "ROOM_1 room",
-   "@icon": "mdi:home-thermometer",
-   "@raw": "0",
-   "state": "off"
-  },
-  "sensor.room_piece_3_temp_thermostat_z1": {
+  "sensor.room_piece_3_temp_de_la_piece": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Temp. thermostat Z1",
+   "@friendly_name": "ROOM_1 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -682,6 +682,6 @@
    "state": "20.5"
   },
-  "select.room_piece_2_derogation_duree_z1": {
-   "@friendly_name": "ROOM_2 Dérogation — durée Z1",
+  "select.room_piece_2_derogation_duree": {
+   "@friendly_name": "ROOM_2 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -748,7 +748,7 @@
    "state": "off"
   },
-  "sensor.room_piece_2_derogation_temps_restant_z1": {
+  "sensor.room_piece_2_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_2 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_2 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -756,4 +756,10 @@
    "state": "0.0"
   },
+  "sensor.room_piece_2_mode_de_la_piece": {
+   "@friendly_name": "ROOM_2 Mode de la pièce",
+   "@icon": "mdi:home-thermometer",
+   "@raw": "4",
+   "state": "heat"
+  },
   "sensor.room_piece_2_mode_eco": {
    "@friendly_name": "ROOM_2 Mode Eco",
@@ -781,13 +787,7 @@
    "state": "off"
   },
-  "sensor.room_piece_2_room": {
-   "@friendly_name": "ROOM_2 room",
-   "@icon": "mdi:home-thermometer",
-   "@raw": "4",
-   "state": "heat"
-  },
-  "sensor.room_piece_2_temp_thermostat_z1": {
+  "sensor.room_piece_2_temp_de_la_piece": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_2 Temp. thermostat Z1",
+   "@friendly_name": "ROOM_2 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

</details>

### murao

Pages : `room_0.png`, `room_1.png`

<details>
<summary>States : 94 lines of diff</summary>

```diff
--- before
+++ after
@@ -181,6 +181,6 @@
    "state": "20.0"
   },
-  "select.room_piece_2_derogation_duree_z1": {
-   "@friendly_name": "ROOM_0 Dérogation — durée Z1",
+  "select.room_piece_2_derogation_duree": {
+   "@friendly_name": "ROOM_0 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -247,7 +247,7 @@
    "state": "off"
   },
-  "sensor.room_piece_2_derogation_temps_restant_z1": {
+  "sensor.room_piece_2_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_0 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_0 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -255,4 +255,10 @@
    "state": "0.0"
   },
+  "sensor.room_piece_2_mode_de_la_piece": {
+   "@friendly_name": "ROOM_0 Mode de la pièce",
+   "@icon": "mdi:home-thermometer",
+   "@raw": "4",
+   "state": "heat"
+  },
   "sensor.room_piece_2_mode_oscillation": {
    "@friendly_name": "ROOM_0 Mode Oscillation",
@@ -275,13 +281,7 @@
    "state": "off"
   },
-  "sensor.room_piece_2_room": {
-   "@friendly_name": "ROOM_0 room",
-   "@icon": "mdi:home-thermometer",
-   "@raw": "4",
-   "state": "heat"
-  },
-  "sensor.room_piece_2_temp_thermostat_z1": {
+  "sensor.room_piece_2_temp_de_la_piece": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Temp. thermostat Z1",
+   "@friendly_name": "ROOM_0 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -419,6 +419,6 @@
    "state": "26.0"
   },
-  "select.room_piece_1_derogation_duree_z1": {
-   "@friendly_name": "ROOM_1 Dérogation — durée Z1",
+  "select.room_piece_1_derogation_duree": {
+   "@friendly_name": "ROOM_1 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -485,7 +485,7 @@
    "state": "off"
   },
-  "sensor.room_piece_1_derogation_temps_restant_z1": {
+  "sensor.room_piece_1_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_1 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_1 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -493,4 +493,10 @@
    "state": "0.0"
   },
+  "sensor.room_piece_1_mode_de_la_piece": {
+   "@friendly_name": "ROOM_1 Mode de la pièce",
+   "@icon": "mdi:home-thermometer",
+   "@raw": "4",
+   "state": "heat"
+  },
   "sensor.room_piece_1_mode_oscillation": {
    "@friendly_name": "ROOM_1 Mode Oscillation",
@@ -513,13 +519,7 @@
    "state": "off"
   },
-  "sensor.room_piece_1_room": {
-   "@friendly_name": "ROOM_1 room",
-   "@icon": "mdi:home-thermometer",
-   "@raw": "4",
-   "state": "heat"
-  },
-  "sensor.room_piece_1_temp_thermostat_z1": {
+  "sensor.room_piece_1_temp_de_la_piece": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Temp. thermostat Z1",
+   "@friendly_name": "ROOM_1 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

</details>

### sauter_radiators

Pages : `room_0.png`, `room_1.png`, `room_2.png`, `room_3.png`, `room_4.png`, `room_5.png`, `room_6.png`, `room_7.png`, `room_8.png`, `room_9.png`

<details>
<summary>States : 482 lines of diff</summary>

```diff
--- before
+++ after
@@ -169,6 +169,6 @@
    "state": "20.0"
   },
-  "select.room_piece_1_derogation_duree_z1": {
-   "@friendly_name": "ROOM_0 Dérogation — durée Z1",
+  "select.room_piece_1_derogation_duree": {
+   "@friendly_name": "ROOM_0 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -235,7 +235,7 @@
    "state": "off"
   },
-  "sensor.room_piece_1_derogation_temps_restant_z1": {
+  "sensor.room_piece_1_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_0 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_0 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -252,18 +252,18 @@
    "state": "off"
   },
-  "sensor.room_piece_1_mode_prog": {
-   "@friendly_name": "ROOM_0 Mode Prog",
-   "@icon": "mdi:clock-outline",
-   "state": "off"
-  },
-  "sensor.room_piece_1_room": {
-   "@friendly_name": "ROOM_0 room",
+  "sensor.room_piece_1_mode_de_la_piece": {
+   "@friendly_name": "ROOM_0 Mode de la pièce",
    "@icon": "mdi:home-thermometer",
    "@raw": "4",
    "state": "heat"
   },
-  "sensor.room_piece_1_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Temp. thermostat Z1",
+  "sensor.room_piece_1_mode_prog": {
+   "@friendly_name": "ROOM_0 Mode Prog",
+   "@icon": "mdi:clock-outline",
+   "state": "off"
+  },
+  "sensor.room_piece_1_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -382,6 +382,6 @@
    "state": "20.0"
   },
-  "select.room_piece_2_derogation_duree_z1": {
-   "@friendly_name": "ROOM_1 Dérogation — durée Z1",
+  "select.room_piece_2_derogation_duree": {
+   "@friendly_name": "ROOM_1 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -456,7 +456,7 @@
    "state": "off"
   },
-  "sensor.room_piece_2_derogation_temps_restant_z1": {
+  "sensor.room_piece_2_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_1 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_1 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -499,18 +499,18 @@
    "state": "off"
   },
-  "sensor.room_piece_2_mode_prog": {
-   "@friendly_name": "ROOM_1 Mode Prog",
-   "@icon": "mdi:clock-outline",
-   "state": "off"
-  },
-  "sensor.room_piece_2_room": {
-   "@friendly_name": "ROOM_1 room",
+  "sensor.room_piece_2_mode_de_la_piece": {
+   "@friendly_name": "ROOM_1 Mode de la pièce",
    "@icon": "mdi:home-thermometer",
    "@raw": "4",
    "state": "heat"
   },
-  "sensor.room_piece_2_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Temp. thermostat Z1",
+  "sensor.room_piece_2_mode_prog": {
+   "@friendly_name": "ROOM_1 Mode Prog",
+   "@icon": "mdi:clock-outline",
+   "state": "off"
+  },
+  "sensor.room_piece_2_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -629,6 +629,6 @@
    "state": "19.0"
   },
-  "select.room_piece_3_derogation_duree_z1": {
-   "@friendly_name": "ROOM_2 Dérogation — durée Z1",
+  "select.room_piece_3_derogation_duree": {
+   "@friendly_name": "ROOM_2 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -703,7 +703,7 @@
    "state": "off"
   },
-  "sensor.room_piece_3_derogation_temps_restant_z1": {
+  "sensor.room_piece_3_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_2 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_2 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -746,18 +746,18 @@
    "state": "off"
   },
-  "sensor.room_piece_3_mode_prog": {
-   "@friendly_name": "ROOM_2 Mode Prog",
-   "@icon": "mdi:clock-outline",
-   "state": "off"
-  },
-  "sensor.room_piece_3_room": {
-   "@friendly_name": "ROOM_2 room",
+  "sensor.room_piece_3_mode_de_la_piece": {
+   "@friendly_name": "ROOM_2 Mode de la pièce",
    "@icon": "mdi:home-thermometer",
    "@raw": "4",
    "state": "heat"
   },
-  "sensor.room_piece_3_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_2 Temp. thermostat Z1",
+  "sensor.room_piece_3_mode_prog": {
+   "@friendly_name": "ROOM_2 Mode Prog",
+   "@icon": "mdi:clock-outline",
+   "state": "off"
+  },
+  "sensor.room_piece_3_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_2 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -876,6 +876,6 @@
    "state": "19.0"
   },
-  "select.room_piece_4_derogation_duree_z1": {
-   "@friendly_name": "ROOM_3 Dérogation — durée Z1",
+  "select.room_piece_4_derogation_duree": {
+   "@friendly_name": "ROOM_3 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -950,7 +950,7 @@
    "state": "off"
   },
-  "sensor.room_piece_4_derogation_temps_restant_z1": {
+  "sensor.room_piece_4_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_3 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_3 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -989,18 +989,18 @@
    "state": "off"
   },
-  "sensor.room_piece_4_mode_prog": {
-   "@friendly_name": "ROOM_3 Mode Prog",
-   "@icon": "mdi:clock-outline",
-   "state": "off"
-  },
-  "sensor.room_piece_4_room": {
-   "@friendly_name": "ROOM_3 room",
+  "sensor.room_piece_4_mode_de_la_piece": {
+   "@friendly_name": "ROOM_3 Mode de la pièce",
    "@icon": "mdi:home-thermometer",
    "@raw": "4",
    "state": "heat"
   },
-  "sensor.room_piece_4_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_3 Temp. thermostat Z1",
+  "sensor.room_piece_4_mode_prog": {
+   "@friendly_name": "ROOM_3 Mode Prog",
+   "@icon": "mdi:clock-outline",
+   "state": "off"
+  },
+  "sensor.room_piece_4_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_3 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -1114,6 +1114,6 @@
    "state": "19.0"
   },
-  "select.room_piece_5_derogation_duree_z1": {
-   "@friendly_name": "ROOM_4 Dérogation — durée Z1",
+  "select.room_piece_5_derogation_duree": {
+   "@friendly_name": "ROOM_4 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -1188,7 +1188,7 @@
    "state": "off"
   },
-  "sensor.room_piece_5_derogation_temps_restant_z1": {
+  "sensor.room_piece_5_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_4 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_4 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -1227,18 +1227,18 @@
    "state": "off"
   },
-  "sensor.room_piece_5_mode_prog": {
-   "@friendly_name": "ROOM_4 Mode Prog",
-   "@icon": "mdi:clock-outline",
-   "state": "off"
-  },
-  "sensor.room_piece_5_room": {
-   "@friendly_name": "ROOM_4 room",
+  "sensor.room_piece_5_mode_de_la_piece": {
+   "@friendly_name": "ROOM_4 Mode de la pièce",
    "@icon": "mdi:home-thermometer",
    "@raw": "4",
    "state": "heat"
   },
-  "sensor.room_piece_5_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_4 Temp. thermostat Z1",
+  "sensor.room_piece_5_mode_prog": {
+   "@friendly_name": "ROOM_4 Mode Prog",
+   "@icon": "mdi:clock-outline",
+   "state": "off"
+  },
+  "sensor.room_piece_5_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_4 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -1352,6 +1352,6 @@
    "state": "19.0"
   },
-  "select.room_piece_6_derogation_duree_z1": {
-   "@friendly_name": "ROOM_5 Dérogation — durée Z1",
+  "select.room_piece_6_derogation_duree": {
+   "@friendly_name": "ROOM_5 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -1418,7 +1418,7 @@
    "state": "off"
   },
-  "sensor.room_piece_6_derogation_temps_restant_z1": {
+  "sensor.room_piece_6_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_5 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_5 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -1431,18 +1431,18 @@
    "state": "off"
   },
-  "sensor.room_piece_6_mode_prog": {
-   "@friendly_name": "ROOM_5 Mode Prog",
-   "@icon": "mdi:clock-outline",
-   "state": "on"
-  },
-  "sensor.room_piece_6_room": {
-   "@friendly_name": "ROOM_5 room",
+  "sensor.room_piece_6_mode_de_la_piece": {
+   "@friendly_name": "ROOM_5 Mode de la pièce",
    "@icon": "mdi:home-thermometer",
    "@raw": "4",
    "state": "heat"
   },
-  "sensor.room_piece_6_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_5 Temp. thermostat Z1",
+  "sensor.room_piece_6_mode_prog": {
+   "@friendly_name": "ROOM_5 Mode Prog",
+   "@icon": "mdi:clock-outline",
+   "state": "on"
+  },
+  "sensor.room_piece_6_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_5 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -1556,6 +1556,6 @@
    "state": "19.0"
   },
-  "select.room_piece_7_derogation_duree_z1": {
-   "@friendly_name": "ROOM_6 Dérogation — durée Z1",
+  "select.room_piece_7_derogation_duree": {
+   "@friendly_name": "ROOM_6 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -1630,7 +1630,7 @@
    "state": "off"
   },
-  "sensor.room_piece_7_derogation_temps_restant_z1": {
+  "sensor.room_piece_7_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_6 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_6 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -1669,18 +1669,18 @@
    "state": "off"
   },
-  "sensor.room_piece_7_mode_prog": {
-   "@friendly_name": "ROOM_6 Mode Prog",
-   "@icon": "mdi:clock-outline",
-   "state": "off"
-  },
-  "sensor.room_piece_7_room": {
-   "@friendly_name": "ROOM_6 room",
+  "sensor.room_piece_7_mode_de_la_piece": {
+   "@friendly_name": "ROOM_6 Mode de la pièce",
    "@icon": "mdi:home-thermometer",
    "@raw": "4",
    "state": "heat"
   },
-  "sensor.room_piece_7_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_6 Temp. thermostat Z1",
+  "sensor.room_piece_7_mode_prog": {
+   "@friendly_name": "ROOM_6 Mode Prog",
+   "@icon": "mdi:clock-outline",
+   "state": "off"
+  },
+  "sensor.room_piece_7_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_6 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -1794,6 +1794,6 @@
    "state": "19.0"
   },
-  "select.room_piece_8_derogation_duree_z1": {
-   "@friendly_name": "ROOM_7 Dérogation — durée Z1",
+  "select.room_piece_8_derogation_duree": {
+   "@friendly_name": "ROOM_7 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -1868,7 +1868,7 @@
    "state": "off"
   },
-  "sensor.room_piece_8_derogation_temps_restant_z1": {
+  "sensor.room_piece_8_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_7 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_7 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -1907,18 +1907,18 @@
    "state": "off"
   },
-  "sensor.room_piece_8_mode_prog": {
-   "@friendly_name": "ROOM_7 Mode Prog",
-   "@icon": "mdi:clock-outline",
-   "state": "off"
-  },
-  "sensor.room_piece_8_room": {
-   "@friendly_name": "ROOM_7 room",
+  "sensor.room_piece_8_mode_de_la_piece": {
+   "@friendly_name": "ROOM_7 Mode de la pièce",
    "@icon": "mdi:home-thermometer",
    "@raw": "4",
    "state": "heat"
   },
-  "sensor.room_piece_8_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_7 Temp. thermostat Z1",
+  "sensor.room_piece_8_mode_prog": {
+   "@friendly_name": "ROOM_7 Mode Prog",
+   "@icon": "mdi:clock-outline",
+   "state": "off"
+  },
+  "sensor.room_piece_8_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_7 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -2032,6 +2032,6 @@
    "state": "19.0"
   },
-  "select.room_piece_9_derogation_duree_z1": {
-   "@friendly_name": "ROOM_8 Dérogation — durée Z1",
+  "select.room_piece_9_derogation_duree": {
+   "@friendly_name": "ROOM_8 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -2106,7 +2106,7 @@
    "state": "off"
   },
-  "sensor.room_piece_9_derogation_temps_restant_z1": {
+  "sensor.room_piece_9_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_8 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_8 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -2145,18 +2145,18 @@
    "state": "off"
   },
-  "sensor.room_piece_9_mode_prog": {
-   "@friendly_name": "ROOM_8 Mode Prog",
-   "@icon": "mdi:clock-outline",
-   "state": "off"
-  },
-  "sensor.room_piece_9_room": {
-   "@friendly_name": "ROOM_8 room",
+  "sensor.room_piece_9_mode_de_la_piece": {
+   "@friendly_name": "ROOM_8 Mode de la pièce",
    "@icon": "mdi:home-thermometer",
    "@raw": "4",
    "state": "heat"
   },
-  "sensor.room_piece_9_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_8 Temp. thermostat Z1",
+  "sensor.room_piece_9_mode_prog": {
+   "@friendly_name": "ROOM_8 Mode Prog",
+   "@icon": "mdi:clock-outline",
+   "state": "off"
+  },
+  "sensor.room_piece_9_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_8 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -2270,6 +2270,6 @@
    "state": "20.0"
   },
-  "select.room_piece_10_derogation_duree_z1": {
-   "@friendly_name": "ROOM_9 Dérogation — durée Z1",
+  "select.room_piece_10_derogation_duree": {
+   "@friendly_name": "ROOM_9 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -2344,7 +2344,7 @@
    "state": "off"
   },
-  "sensor.room_piece_10_derogation_temps_restant_z1": {
+  "sensor.room_piece_10_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_9 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_9 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -2387,18 +2387,18 @@
    "state": "off"
   },
-  "sensor.room_piece_10_mode_prog": {
-   "@friendly_name": "ROOM_9 Mode Prog",
-   "@icon": "mdi:clock-outline",
-   "state": "off"
-  },
-  "sensor.room_piece_10_room": {
-   "@friendly_name": "ROOM_9 room",
+  "sensor.room_piece_10_mode_de_la_piece": {
+   "@friendly_name": "ROOM_9 Mode de la pièce",
    "@icon": "mdi:home-thermometer",
    "@raw": "4",
    "state": "heat"
   },
-  "sensor.room_piece_10_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_9 Temp. thermostat Z1",
+  "sensor.room_piece_10_mode_prog": {
+   "@friendly_name": "ROOM_9 Mode Prog",
+   "@icon": "mdi:clock-outline",
+   "state": "off"
+  },
+  "sensor.room_piece_10_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_9 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

</details>

### divali_neo

Pages : `room_0.png`, `room_1.png`

<details>
<summary>States : 114 lines of diff</summary>

```diff
--- before
+++ after
@@ -169,6 +169,6 @@
    "state": "19.0"
   },
-  "select.room_piece_1_derogation_duree_z1": {
-   "@friendly_name": "ROOM_0 Dérogation — durée Z1",
+  "select.room_piece_1_derogation_duree": {
+   "@friendly_name": "ROOM_0 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -248,7 +248,7 @@
    "state": "off"
   },
-  "sensor.room_piece_1_derogation_temps_restant_z1": {
+  "sensor.room_piece_1_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_0 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_0 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -272,22 +272,22 @@
    "state": "off"
   },
-  "sensor.room_piece_1_mode_prog": {
-   "@friendly_name": "ROOM_0 Mode Prog",
-   "@icon": "mdi:clock-outline",
-   "state": "on"
-  },
-  "sensor.room_piece_1_planification_adaptative": {
-   "@friendly_name": "ROOM_0 Planification adaptative",
-   "state": "off"
-  },
-  "sensor.room_piece_1_room": {
-   "@friendly_name": "ROOM_0 room",
+  "sensor.room_piece_1_mode_de_la_piece": {
+   "@friendly_name": "ROOM_0 Mode de la pièce",
    "@icon": "mdi:home-thermometer",
    "@raw": "4",
    "state": "heat"
   },
-  "sensor.room_piece_1_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Temp. thermostat Z1",
+  "sensor.room_piece_1_mode_prog": {
+   "@friendly_name": "ROOM_0 Mode Prog",
+   "@icon": "mdi:clock-outline",
+   "state": "on"
+  },
+  "sensor.room_piece_1_planification_adaptative": {
+   "@friendly_name": "ROOM_0 Planification adaptative",
+   "state": "off"
+  },
+  "sensor.room_piece_1_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -416,6 +416,6 @@
    "state": "19.0"
   },
-  "select.room_piece_2_derogation_duree_z1": {
-   "@friendly_name": "ROOM_1 Dérogation — durée Z1",
+  "select.room_piece_2_derogation_duree": {
+   "@friendly_name": "ROOM_1 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -495,7 +495,7 @@
    "state": "off"
   },
-  "sensor.room_piece_2_derogation_temps_restant_z1": {
+  "sensor.room_piece_2_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_1 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_1 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -519,22 +519,22 @@
    "state": "off"
   },
-  "sensor.room_piece_2_mode_prog": {
-   "@friendly_name": "ROOM_1 Mode Prog",
-   "@icon": "mdi:clock-outline",
-   "state": "on"
-  },
-  "sensor.room_piece_2_planification_adaptative": {
-   "@friendly_name": "ROOM_1 Planification adaptative",
-   "state": "off"
-  },
-  "sensor.room_piece_2_room": {
-   "@friendly_name": "ROOM_1 room",
+  "sensor.room_piece_2_mode_de_la_piece": {
+   "@friendly_name": "ROOM_1 Mode de la pièce",
    "@icon": "mdi:home-thermometer",
    "@raw": "4",
    "state": "heat"
   },
-  "sensor.room_piece_2_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Temp. thermostat Z1",
+  "sensor.room_piece_2_mode_prog": {
+   "@friendly_name": "ROOM_1 Mode Prog",
+   "@icon": "mdi:clock-outline",
+   "state": "on"
+  },
+  "sensor.room_piece_2_planification_adaptative": {
+   "@friendly_name": "ROOM_1 Planification adaptative",
+   "state": "off"
+  },
+  "sensor.room_piece_2_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

</details>

### riva

Pages : `riva_5_0750w_blc_bri-bis.png`, `riva_5_0750w_blc_bri.png`

<details>
<summary>States : 60 lines of diff</summary>

```diff
--- before
+++ after
@@ -152,7 +152,7 @@
    "state": "heat"
   },
-  "sensor.riva_5_0750w_blc_bri_consommation_2": {
+  "sensor.riva_5_0750w_blc_bri_consommation_electrique_chauffage_2": {
    "@device_class": "energy",
-   "@friendly_name": "RIVA 5 0750W BLC BRI  Consommation",
+   "@friendly_name": "RIVA 5 0750W BLC BRI  Consommation électrique chauffage",
    "@state_class": "total_increasing",
    "@unit_of_measurement": "kWh",
@@ -207,6 +207,6 @@
    "state": "TEST"
   },
-  "sensor.riva_5_0750w_blc_bri_numero_de_produit_2": {
-   "@friendly_name": "RIVA 5 0750W BLC BRI  Numéro de Produit",
+  "sensor.riva_5_0750w_blc_bri_numero_de_serie_principal_2": {
+   "@friendly_name": "RIVA 5 0750W BLC BRI  Numéro de série principal",
    "@icon": "mdi:tag",
    "state": "TEST"
@@ -220,7 +220,7 @@
    "state": "-47.0"
   },
-  "sensor.riva_5_0750w_blc_bri_temp_thermostat_z1_2": {
+  "sensor.riva_5_0750w_blc_bri_temp_de_la_piece_2": {
    "@device_class": "temperature",
-   "@friendly_name": "RIVA 5 0750W BLC BRI  Temp. thermostat Z1",
+   "@friendly_name": "RIVA 5 0750W BLC BRI  Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -414,7 +414,7 @@
    "state": "heat"
   },
-  "sensor.riva_5_0750w_blc_bri_consommation": {
+  "sensor.riva_5_0750w_blc_bri_consommation_electrique_chauffage": {
    "@device_class": "energy",
-   "@friendly_name": "RIVA 5 0750W BLC BRI  Consommation",
+   "@friendly_name": "RIVA 5 0750W BLC BRI  Consommation électrique chauffage",
    "@state_class": "total_increasing",
    "@unit_of_measurement": "kWh",
@@ -469,6 +469,6 @@
    "state": "TEST"
   },
-  "sensor.riva_5_0750w_blc_bri_numero_de_produit": {
-   "@friendly_name": "RIVA 5 0750W BLC BRI  Numéro de Produit",
+  "sensor.riva_5_0750w_blc_bri_numero_de_serie_principal": {
+   "@friendly_name": "RIVA 5 0750W BLC BRI  Numéro de série principal",
    "@icon": "mdi:tag",
    "state": "TEST"
@@ -482,7 +482,7 @@
    "state": "-36.0"
   },
-  "sensor.riva_5_0750w_blc_bri_temp_thermostat_z1": {
+  "sensor.riva_5_0750w_blc_bri_temp_de_la_piece": {
    "@device_class": "temperature",
-   "@friendly_name": "RIVA 5 0750W BLC BRI  Temp. thermostat Z1",
+   "@friendly_name": "RIVA 5 0750W BLC BRI  Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

</details>

### alfea_s

Pages : `alfea_excellia_s.png`, `generator_0_default.png`, `tesc_0_default.png`, `tesc_1_default.png`

<details>
<summary>States : 120 lines of diff</summary>

```diff
--- before
+++ after
@@ -55,7 +55,7 @@
    "state": "OK"
   },
-  "sensor.alfea_excellia_s_consommation": {
+  "sensor.alfea_excellia_s_consommation_electrique_chauffage": {
    "@device_class": "energy",
-   "@friendly_name": "ALFEA EXCELLIA S Consommation",
+   "@friendly_name": "ALFEA EXCELLIA S Consommation électrique chauffage",
    "@state_class": "total_increasing",
    "@unit_of_measurement": "kWh",
@@ -82,9 +82,4 @@
    "state": "TEST"
   },
-  "sensor.alfea_excellia_s_numero_de_produit": {
-   "@friendly_name": "ALFEA EXCELLIA S Numéro de Produit",
-   "@icon": "mdi:tag",
-   "state": "TEST"
-  },
   "sensor.alfea_excellia_s_numero_de_serie": {
    "@friendly_name": "ALFEA EXCELLIA S Numéro de Série",
@@ -92,4 +87,9 @@
    "state": "TEST"
   },
+  "sensor.alfea_excellia_s_numero_de_serie_de_l_appareil": {
+   "@friendly_name": "ALFEA EXCELLIA S Numéro de série de l'appareil",
+   "@icon": "mdi:tag",
+   "state": "TEST"
+  },
   "sensor.alfea_excellia_s_signal_wifi": {
    "@device_class": "signal_strength",
@@ -100,7 +100,7 @@
    "state": "-28.0"
   },
-  "sensor.alfea_excellia_s_temp_chaudiere": {
-   "@device_class": "temperature",
-   "@friendly_name": "ALFEA EXCELLIA S Temp. chaudière",
+  "sensor.alfea_excellia_s_temp_de_depart_d_eau": {
+   "@device_class": "temperature",
+   "@friendly_name": "ALFEA EXCELLIA S Temp. de départ d'eau",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -174,14 +174,14 @@
    "state": "1.22"
   },
-  "sensor.generator_temp_chaudiere": {
-   "@device_class": "temperature",
-   "@friendly_name": "GENERATOR_0 DEFAULT Temp. chaudière",
+  "sensor.generator_temp_de_depart_d_eau": {
+   "@device_class": "temperature",
+   "@friendly_name": "GENERATOR_0 DEFAULT Temp. de départ d'eau",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
    "state": "23.07"
   },
-  "sensor.generator_temp_echappement": {
-   "@device_class": "temperature",
-   "@friendly_name": "GENERATOR_0 DEFAULT Temp. échappement",
+  "sensor.generator_temp_de_retour_d_eau": {
+   "@device_class": "temperature",
+   "@friendly_name": "GENERATOR_0 DEFAULT Temp. de retour d'eau",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -408,17 +408,17 @@
    "state": "<now>"
   },
-  "sensor.water_circuit_piece_1_temp_chaudiere": {
-   "@device_class": "temperature",
-   "@friendly_name": "TESC_0 DEFAULT Temp. chaudière",
+  "sensor.water_circuit_piece_1_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "TESC_0 DEFAULT Temp. consigne",
+   "@state_class": "measurement",
+   "@unit_of_measurement": "°C",
+   "state": "0.0"
+  },
+  "sensor.water_circuit_piece_1_temp_de_depart_d_eau": {
+   "@device_class": "temperature",
+   "@friendly_name": "TESC_0 DEFAULT Temp. de départ d'eau",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
    "state": "23.07"
-  },
-  "sensor.water_circuit_piece_1_temp_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "TESC_0 DEFAULT Temp. consigne",
-   "@state_class": "measurement",
-   "@unit_of_measurement": "°C",
-   "state": "0.0"
   }
  },
@@ -448,17 +448,17 @@
    "state": "<now>"
   },
-  "sensor.water_circuit_piece_2_temp_chaudiere": {
-   "@device_class": "temperature",
-   "@friendly_name": "TESC_1 DEFAULT Temp. chaudière",
+  "sensor.water_circuit_piece_2_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "TESC_1 DEFAULT Temp. consigne",
+   "@state_class": "measurement",
+   "@unit_of_measurement": "°C",
+   "state": "20.0"
+  },
+  "sensor.water_circuit_piece_2_temp_de_depart_d_eau": {
+   "@device_class": "temperature",
+   "@friendly_name": "TESC_1 DEFAULT Temp. de départ d'eau",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
    "state": "22.28"
-  },
-  "sensor.water_circuit_piece_2_temp_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "TESC_1 DEFAULT Temp. consigne",
-   "@state_class": "measurement",
-   "@unit_of_measurement": "°C",
-   "state": "20.0"
   }
  }
```

</details>

### extensa_s_duo

Pages : `alfea_extensa_s-bis.png`, `alfea_extensa_s.png`, `marapi_2_750w.png`, `tesc_0_default.png`

<details>
<summary>States : 131 lines of diff</summary>

```diff
--- before
+++ after
@@ -55,14 +55,14 @@
    "state": "OK"
   },
-  "sensor.alfea_extensa_s_duo_consommation": {
+  "sensor.alfea_extensa_s_duo_consommation_electrique_chauffage": {
    "@device_class": "energy",
-   "@friendly_name": "Alfea Extensa S Consommation",
+   "@friendly_name": "Alfea Extensa S Consommation électrique chauffage",
    "@state_class": "total_increasing",
    "@unit_of_measurement": "kWh",
    "state": "940.391"
   },
-  "sensor.alfea_extensa_s_duo_consommation_2": {
+  "sensor.alfea_extensa_s_duo_consommation_electrique_eau_chaude": {
    "@device_class": "energy",
-   "@friendly_name": "Alfea Extensa S Consommation",
+   "@friendly_name": "Alfea Extensa S Consommation électrique eau chaude",
    "@state_class": "total_increasing",
    "@unit_of_measurement": "kWh",
@@ -89,9 +89,4 @@
    "state": "TEST"
   },
-  "sensor.alfea_extensa_s_duo_numero_de_produit": {
-   "@friendly_name": "Alfea Extensa S Numéro de Produit",
-   "@icon": "mdi:tag",
-   "state": "TEST"
-  },
   "sensor.alfea_extensa_s_duo_numero_de_serie": {
    "@friendly_name": "Alfea Extensa S Numéro de Série",
@@ -99,4 +94,9 @@
    "state": "TEST"
   },
+  "sensor.alfea_extensa_s_duo_numero_de_serie_de_l_appareil": {
+   "@friendly_name": "Alfea Extensa S Numéro de série de l'appareil",
+   "@icon": "mdi:tag",
+   "state": "TEST"
+  },
   "sensor.alfea_extensa_s_duo_signal_wifi": {
    "@device_class": "signal_strength",
@@ -107,7 +107,7 @@
    "state": "-44.0"
   },
-  "sensor.alfea_extensa_s_duo_temp_chaudiere": {
-   "@device_class": "temperature",
-   "@friendly_name": "Alfea Extensa S Temp. chaudière",
+  "sensor.alfea_extensa_s_duo_temp_de_depart_d_eau": {
+   "@device_class": "temperature",
+   "@friendly_name": "Alfea Extensa S Temp. de départ d'eau",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -181,14 +181,14 @@
    "state": "1.58"
   },
-  "sensor.alfea_extensa_s_duo_temp_chaudiere_2": {
-   "@device_class": "temperature",
-   "@friendly_name": "Alfea Extensa S Temp. chaudière",
+  "sensor.alfea_extensa_s_duo_temp_de_depart_d_eau_2": {
+   "@device_class": "temperature",
+   "@friendly_name": "Alfea Extensa S Temp. de départ d'eau",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
    "state": "34.86"
   },
-  "sensor.alfea_extensa_s_duo_temp_echappement": {
-   "@device_class": "temperature",
-   "@friendly_name": "Alfea Extensa S Temp. échappement",
+  "sensor.alfea_extensa_s_duo_temp_de_retour_d_eau": {
+   "@device_class": "temperature",
+   "@friendly_name": "Alfea Extensa S Temp. de retour d'eau",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -509,7 +509,7 @@
    "state": "OK"
   },
-  "sensor.marapi_2_0750w_blc_consommation": {
+  "sensor.marapi_2_0750w_blc_consommation_electrique_chauffage": {
    "@device_class": "energy",
-   "@friendly_name": "MARAPI 2 750W Consommation",
+   "@friendly_name": "MARAPI 2 750W Consommation électrique chauffage",
    "@state_class": "total_increasing",
    "@unit_of_measurement": "kWh",
@@ -564,6 +564,6 @@
    "state": "TEST"
   },
-  "sensor.marapi_2_0750w_blc_numero_de_produit": {
-   "@friendly_name": "MARAPI 2 750W Numéro de Produit",
+  "sensor.marapi_2_0750w_blc_numero_de_serie_principal": {
+   "@friendly_name": "MARAPI 2 750W Numéro de série principal",
    "@icon": "mdi:tag",
    "state": "TEST"
@@ -577,7 +577,7 @@
    "state": "-74.0"
   },
-  "sensor.marapi_2_0750w_blc_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "MARAPI 2 750W Temp. thermostat Z1",
+  "sensor.marapi_2_0750w_blc_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "MARAPI 2 750W Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -873,17 +873,17 @@
    "state": "<now>"
   },
-  "sensor.water_circuit_piece_1_temp_chaudiere": {
-   "@device_class": "temperature",
-   "@friendly_name": "TESC_0 DEFAULT Temp. chaudière",
+  "sensor.water_circuit_piece_1_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "TESC_0 DEFAULT Temp. consigne",
+   "@state_class": "measurement",
+   "@unit_of_measurement": "°C",
+   "state": "34.66"
+  },
+  "sensor.water_circuit_piece_1_temp_de_depart_d_eau": {
+   "@device_class": "temperature",
+   "@friendly_name": "TESC_0 DEFAULT Temp. de départ d'eau",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
    "state": "35.83"
-  },
-  "sensor.water_circuit_piece_1_temp_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "TESC_0 DEFAULT Temp. consigne",
-   "@state_class": "measurement",
-   "@unit_of_measurement": "°C",
-   "state": "34.66"
   }
  }
```

</details>

### calypso

Pages : `discover_default.png`, `room_0.png`, `room_1.png`, `room_2.png`, `room_3.png`

<details>
<summary>States : 219 lines of diff</summary>

```diff
--- before
+++ after
@@ -415,14 +415,14 @@
    "state": "OK"
   },
-  "sensor.calypso_split_interface_consommation": {
+  "sensor.calypso_split_interface_consommation_electrique_chauffage": {
    "@device_class": "energy",
-   "@friendly_name": "DISCOVER DEFAULT Consommation",
+   "@friendly_name": "DISCOVER DEFAULT Consommation électrique chauffage",
    "@state_class": "total_increasing",
    "@unit_of_measurement": "kWh",
    "state": "0.0"
   },
-  "sensor.calypso_split_interface_consommation_2": {
+  "sensor.calypso_split_interface_consommation_electrique_eau_chaude": {
    "@device_class": "energy",
-   "@friendly_name": "DISCOVER DEFAULT Consommation",
+   "@friendly_name": "DISCOVER DEFAULT Consommation électrique eau chaude",
    "@state_class": "total_increasing",
    "@unit_of_measurement": "kWh",
@@ -449,6 +449,6 @@
    "state": "TEST"
   },
-  "sensor.calypso_split_interface_numero_de_produit": {
-   "@friendly_name": "DISCOVER DEFAULT Numéro de Produit",
+  "sensor.calypso_split_interface_numero_de_serie_principal": {
+   "@friendly_name": "DISCOVER DEFAULT Numéro de série principal",
    "@icon": "mdi:tag",
    "state": "TEST"
@@ -568,6 +568,6 @@
    "state": "19.0"
   },
-  "select.room_piece_1_derogation_duree_z1": {
-   "@friendly_name": "ROOM_0 Dérogation — durée Z1",
+  "select.room_piece_1_derogation_duree": {
+   "@friendly_name": "ROOM_0 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -634,7 +634,7 @@
    "state": "off"
   },
-  "sensor.room_piece_1_derogation_temps_restant_z1": {
+  "sensor.room_piece_1_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_0 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_0 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -647,18 +647,18 @@
    "state": "off"
   },
-  "sensor.room_piece_1_mode_prog": {
-   "@friendly_name": "ROOM_0 Mode Prog",
-   "@icon": "mdi:clock-outline",
-   "state": "off"
-  },
-  "sensor.room_piece_1_room": {
-   "@friendly_name": "ROOM_0 room",
+  "sensor.room_piece_1_mode_de_la_piece": {
+   "@friendly_name": "ROOM_0 Mode de la pièce",
    "@icon": "mdi:home-thermometer",
    "@raw": "4",
    "state": "heat"
   },
-  "sensor.room_piece_1_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Temp. thermostat Z1",
+  "sensor.room_piece_1_mode_prog": {
+   "@friendly_name": "ROOM_0 Mode Prog",
+   "@icon": "mdi:clock-outline",
+   "state": "off"
+  },
+  "sensor.room_piece_1_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -772,6 +772,6 @@
    "state": "19.0"
   },
-  "select.room_piece_2_derogation_duree_z1": {
-   "@friendly_name": "ROOM_1 Dérogation — durée Z1",
+  "select.room_piece_2_derogation_duree": {
+   "@friendly_name": "ROOM_1 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -838,7 +838,7 @@
    "state": "off"
   },
-  "sensor.room_piece_2_derogation_temps_restant_z1": {
+  "sensor.room_piece_2_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_1 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_1 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -851,4 +851,10 @@
    "state": "off"
   },
+  "sensor.room_piece_2_mode_de_la_piece": {
+   "@friendly_name": "ROOM_1 Mode de la pièce",
+   "@icon": "mdi:home-thermometer",
+   "@raw": "0",
+   "state": "off"
+  },
   "sensor.room_piece_2_mode_prog": {
    "@friendly_name": "ROOM_1 Mode Prog",
@@ -856,13 +862,7 @@
    "state": "off"
   },
-  "sensor.room_piece_2_room": {
-   "@friendly_name": "ROOM_1 room",
-   "@icon": "mdi:home-thermometer",
-   "@raw": "0",
-   "state": "off"
-  },
-  "sensor.room_piece_2_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Temp. thermostat Z1",
+  "sensor.room_piece_2_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_1 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -976,6 +976,6 @@
    "state": "19.0"
   },
-  "select.room_piece_3_derogation_duree_z1": {
-   "@friendly_name": "ROOM_2 Dérogation — durée Z1",
+  "select.room_piece_3_derogation_duree": {
+   "@friendly_name": "ROOM_2 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -1042,7 +1042,7 @@
    "state": "off"
   },
-  "sensor.room_piece_3_derogation_temps_restant_z1": {
+  "sensor.room_piece_3_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_2 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_2 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -1055,4 +1055,10 @@
    "state": "on"
   },
+  "sensor.room_piece_3_mode_de_la_piece": {
+   "@friendly_name": "ROOM_2 Mode de la pièce",
+   "@icon": "mdi:home-thermometer",
+   "@raw": "0",
+   "state": "off"
+  },
   "sensor.room_piece_3_mode_prog": {
    "@friendly_name": "ROOM_2 Mode Prog",
@@ -1060,13 +1066,7 @@
    "state": "off"
   },
-  "sensor.room_piece_3_room": {
-   "@friendly_name": "ROOM_2 room",
-   "@icon": "mdi:home-thermometer",
-   "@raw": "0",
-   "state": "off"
-  },
-  "sensor.room_piece_3_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_2 Temp. thermostat Z1",
+  "sensor.room_piece_3_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_2 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -1180,6 +1180,6 @@
    "state": "19.0"
   },
-  "select.room_piece_4_derogation_duree_z1": {
-   "@friendly_name": "ROOM_3 Dérogation — durée Z1",
+  "select.room_piece_4_derogation_duree": {
+   "@friendly_name": "ROOM_3 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -1246,7 +1246,7 @@
    "state": "off"
   },
-  "sensor.room_piece_4_derogation_temps_restant_z1": {
+  "sensor.room_piece_4_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_3 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_3 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -1263,4 +1263,10 @@
    "state": "on"
   },
+  "sensor.room_piece_4_mode_de_la_piece": {
+   "@friendly_name": "ROOM_3 Mode de la pièce",
+   "@icon": "mdi:home-thermometer",
+   "@raw": "0",
+   "state": "off"
+  },
   "sensor.room_piece_4_mode_prog": {
    "@friendly_name": "ROOM_3 Mode Prog",
@@ -1268,13 +1274,7 @@
    "state": "off"
   },
-  "sensor.room_piece_4_room": {
-   "@friendly_name": "ROOM_3 room",
-   "@icon": "mdi:home-thermometer",
-   "@raw": "0",
-   "state": "off"
-  },
-  "sensor.room_piece_4_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_3 Temp. thermostat Z1",
+  "sensor.room_piece_4_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_3 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

</details>

### thermostat

Pages : `room_0.png`

<details>
<summary>States : 49 lines of diff</summary>

```diff
--- before
+++ after
@@ -169,6 +169,6 @@
    "state": "20.0"
   },
-  "select.room_piece_1_derogation_duree_z1": {
-   "@friendly_name": "ROOM_0 Dérogation — durée Z1",
+  "select.room_piece_1_derogation_duree": {
+   "@friendly_name": "ROOM_0 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -243,7 +243,7 @@
    "state": "off"
   },
-  "sensor.room_piece_1_derogation_temps_restant_z1": {
+  "sensor.room_piece_1_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_0 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_0 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -268,4 +268,10 @@
    "state": "off"
   },
+  "sensor.room_piece_1_mode_de_la_piece": {
+   "@friendly_name": "ROOM_0 Mode de la pièce",
+   "@icon": "mdi:home-thermometer",
+   "@raw": "4",
+   "state": "heat"
+  },
   "sensor.room_piece_1_mode_prog": {
    "@friendly_name": "ROOM_0 Mode Prog",
@@ -273,13 +279,7 @@
    "state": "on"
   },
-  "sensor.room_piece_1_room": {
-   "@friendly_name": "ROOM_0 room",
-   "@icon": "mdi:home-thermometer",
-   "@raw": "4",
-   "state": "heat"
-  },
-  "sensor.room_piece_1_temp_thermostat_z1": {
-   "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Temp. thermostat Z1",
+  "sensor.room_piece_1_temp_de_la_piece": {
+   "@device_class": "temperature",
+   "@friendly_name": "ROOM_0 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

</details>

### naviclim

Pages : `clif_default.png`, `room_0.png`, `room_1.png`, `room_2.png`, `room_3.png`, `room_4.png`

<details>
<summary>States : 241 lines of diff</summary>

```diff
--- before
+++ after
@@ -60,6 +60,6 @@
    "state": "GMT+2"
   },
-  "sensor.naviclim_hub_numero_de_produit": {
-   "@friendly_name": "CLIF Default Numéro de Produit",
+  "sensor.naviclim_hub_numero_de_serie_principal": {
+   "@friendly_name": "CLIF Default Numéro de série principal",
    "@icon": "mdi:tag",
    "state": "TEST"
@@ -187,6 +187,6 @@
    "state": "20.0"
   },
-  "select.room_piece_1_derogation_duree_z1": {
-   "@friendly_name": "ROOM_0 Dérogation — durée Z1",
+  "select.room_piece_1_derogation_duree": {
+   "@friendly_name": "ROOM_0 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -253,7 +253,7 @@
    "state": "off"
   },
-  "sensor.room_piece_1_derogation_temps_restant_z1": {
+  "sensor.room_piece_1_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_0 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_0 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -261,4 +261,10 @@
    "state": "0.0"
   },
+  "sensor.room_piece_1_mode_de_la_piece": {
+   "@friendly_name": "ROOM_0 Mode de la pièce",
+   "@icon": "mdi:home-thermometer",
+   "@raw": "0",
+   "state": "off"
+  },
   "sensor.room_piece_1_mode_eco": {
    "@friendly_name": "ROOM_0 Mode Eco",
@@ -286,13 +292,7 @@
    "state": "off"
   },
-  "sensor.room_piece_1_room": {
-   "@friendly_name": "ROOM_0 room",
-   "@icon": "mdi:home-thermometer",
-   "@raw": "0",
-   "state": "off"
-  },
-  "sensor.room_piece_1_temp_thermostat_z1": {
+  "sensor.room_piece_1_temp_de_la_piece": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_0 Temp. thermostat Z1",
+   "@friendly_name": "ROOM_0 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -437,6 +437,6 @@
    "state": "20.0"
   },
-  "select.room_piece_2_derogation_duree_z1": {
-   "@friendly_name": "ROOM_1 Dérogation — durée Z1",
+  "select.room_piece_2_derogation_duree": {
+   "@friendly_name": "ROOM_1 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -503,7 +503,7 @@
    "state": "off"
   },
-  "sensor.room_piece_2_derogation_temps_restant_z1": {
+  "sensor.room_piece_2_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_1 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_1 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -511,4 +511,10 @@
    "state": "0.0"
   },
+  "sensor.room_piece_2_mode_de_la_piece": {
+   "@friendly_name": "ROOM_1 Mode de la pièce",
+   "@icon": "mdi:home-thermometer",
+   "@raw": "0",
+   "state": "off"
+  },
   "sensor.room_piece_2_mode_eco": {
    "@friendly_name": "ROOM_1 Mode Eco",
@@ -536,13 +542,7 @@
    "state": "off"
   },
-  "sensor.room_piece_2_room": {
-   "@friendly_name": "ROOM_1 room",
-   "@icon": "mdi:home-thermometer",
-   "@raw": "0",
-   "state": "off"
-  },
-  "sensor.room_piece_2_temp_thermostat_z1": {
+  "sensor.room_piece_2_temp_de_la_piece": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_1 Temp. thermostat Z1",
+   "@friendly_name": "ROOM_1 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -687,6 +687,6 @@
    "state": "20.0"
   },
-  "select.room_piece_3_derogation_duree_z1": {
-   "@friendly_name": "ROOM_2 Dérogation — durée Z1",
+  "select.room_piece_3_derogation_duree": {
+   "@friendly_name": "ROOM_2 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -753,7 +753,7 @@
    "state": "off"
   },
-  "sensor.room_piece_3_derogation_temps_restant_z1": {
+  "sensor.room_piece_3_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_2 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_2 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -761,4 +761,10 @@
    "state": "0.0"
   },
+  "sensor.room_piece_3_mode_de_la_piece": {
+   "@friendly_name": "ROOM_2 Mode de la pièce",
+   "@icon": "mdi:home-thermometer",
+   "@raw": "0",
+   "state": "off"
+  },
   "sensor.room_piece_3_mode_eco": {
    "@friendly_name": "ROOM_2 Mode Eco",
@@ -786,13 +792,7 @@
    "state": "off"
   },
-  "sensor.room_piece_3_room": {
-   "@friendly_name": "ROOM_2 room",
-   "@icon": "mdi:home-thermometer",
-   "@raw": "0",
-   "state": "off"
-  },
-  "sensor.room_piece_3_temp_thermostat_z1": {
+  "sensor.room_piece_3_temp_de_la_piece": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_2 Temp. thermostat Z1",
+   "@friendly_name": "ROOM_2 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -938,6 +938,6 @@
    "state": "20.0"
   },
-  "select.room_piece_4_derogation_duree_z1": {
-   "@friendly_name": "ROOM_3 Dérogation — durée Z1",
+  "select.room_piece_4_derogation_duree": {
+   "@friendly_name": "ROOM_3 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -1004,7 +1004,7 @@
    "state": "off"
   },
-  "sensor.room_piece_4_derogation_temps_restant_z1": {
+  "sensor.room_piece_4_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_3 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_3 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -1012,4 +1012,10 @@
    "state": "0.0"
   },
+  "sensor.room_piece_4_mode_de_la_piece": {
+   "@friendly_name": "ROOM_3 Mode de la pièce",
+   "@icon": "mdi:home-thermometer",
+   "@raw": "0",
+   "state": "off"
+  },
   "sensor.room_piece_4_mode_eco": {
    "@friendly_name": "ROOM_3 Mode Eco",
@@ -1037,13 +1043,7 @@
    "state": "off"
   },
-  "sensor.room_piece_4_room": {
-   "@friendly_name": "ROOM_3 room",
-   "@icon": "mdi:home-thermometer",
-   "@raw": "0",
-   "state": "off"
-  },
-  "sensor.room_piece_4_temp_thermostat_z1": {
+  "sensor.room_piece_4_temp_de_la_piece": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_3 Temp. thermostat Z1",
+   "@friendly_name": "ROOM_3 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -1188,6 +1188,6 @@
    "state": "20.0"
   },
-  "select.room_piece_5_derogation_duree_z1": {
-   "@friendly_name": "ROOM_4 Dérogation — durée Z1",
+  "select.room_piece_5_derogation_duree": {
+   "@friendly_name": "ROOM_4 Dérogation — durée",
    "@icon": "mdi:clock-outline",
    "@options": [
@@ -1254,7 +1254,7 @@
    "state": "off"
   },
-  "sensor.room_piece_5_derogation_temps_restant_z1": {
+  "sensor.room_piece_5_derogation_temps_restant": {
    "@device_class": "duration",
-   "@friendly_name": "ROOM_4 Dérogation — temps restant Z1",
+   "@friendly_name": "ROOM_4 Dérogation — temps restant",
    "@icon": "mdi:clock-outline",
    "@state_class": "measurement",
@@ -1262,4 +1262,10 @@
    "state": "0.0"
   },
+  "sensor.room_piece_5_mode_de_la_piece": {
+   "@friendly_name": "ROOM_4 Mode de la pièce",
+   "@icon": "mdi:home-thermometer",
+   "@raw": "0",
+   "state": "off"
+  },
   "sensor.room_piece_5_mode_eco": {
    "@friendly_name": "ROOM_4 Mode Eco",
@@ -1287,13 +1293,7 @@
    "state": "off"
   },
-  "sensor.room_piece_5_room": {
-   "@friendly_name": "ROOM_4 room",
-   "@icon": "mdi:home-thermometer",
-   "@raw": "0",
-   "state": "off"
-  },
-  "sensor.room_piece_5_temp_thermostat_z1": {
+  "sensor.room_piece_5_temp_de_la_piece": {
    "@device_class": "temperature",
-   "@friendly_name": "ROOM_4 Temp. thermostat Z1",
+   "@friendly_name": "ROOM_4 Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

</details>

### doris

Pages : `doris_2000w_blc_bri.png`

<details>
<summary>States : 31 lines of diff</summary>

```diff
--- before
+++ after
@@ -151,7 +151,7 @@
    "state": "heat"
   },
-  "sensor.doris_2000w_blc_bri_consommation": {
+  "sensor.doris_2000w_blc_bri_consommation_electrique_chauffage": {
    "@device_class": "energy",
-   "@friendly_name": "DORIS 2000W BLC BRI Consommation",
+   "@friendly_name": "DORIS 2000W BLC BRI Consommation électrique chauffage",
    "@state_class": "total_increasing",
    "@unit_of_measurement": "kWh",
@@ -206,6 +206,6 @@
    "state": "TEST"
   },
-  "sensor.doris_2000w_blc_bri_numero_de_produit": {
-   "@friendly_name": "DORIS 2000W BLC BRI Numéro de Produit",
+  "sensor.doris_2000w_blc_bri_numero_de_serie_principal": {
+   "@friendly_name": "DORIS 2000W BLC BRI Numéro de série principal",
    "@icon": "mdi:tag",
    "state": "TEST"
@@ -219,7 +219,7 @@
    "state": "-32.0"
   },
-  "sensor.doris_2000w_blc_bri_temp_thermostat_z1": {
+  "sensor.doris_2000w_blc_bri_temp_de_la_piece": {
    "@device_class": "temperature",
-   "@friendly_name": "DORIS 2000W BLC BRI Temp. thermostat Z1",
+   "@friendly_name": "DORIS 2000W BLC BRI Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

</details>

### hybrellia

Pages : `hybrellia-bis.png`, `hybrellia.png`

<details>
<summary>States : 131 lines of diff</summary>

```diff
--- before
+++ after
@@ -137,5 +137,5 @@
  },
  "hybrellia (HYBRELLIA)": {
-  "binary_sensor.hybrellia_cozytouch_2": {
+  "binary_sensor.hybrellia_cozytouch": {
    "@consecutive_failures": 0,
    "@device_class": "connectivity",
@@ -191,21 +191,7 @@
    "state": "OK"
   },
-  "sensor.hybrellia_consommation": {
+  "sensor.hybrellia_consommation_de_gaz_chauffage": {
    "@device_class": "energy",
-   "@friendly_name": "HYBRELLIA Consommation",
-   "@state_class": "total_increasing",
-   "@unit_of_measurement": "kWh",
-   "state": "2977.806"
-  },
-  "sensor.hybrellia_consommation_2": {
-   "@device_class": "energy",
-   "@friendly_name": "HYBRELLIA Consommation",
-   "@state_class": "total_increasing",
-   "@unit_of_measurement": "kWh",
-   "state": "17.08"
-  },
-  "sensor.hybrellia_consommation_ch": {
-   "@device_class": "energy",
-   "@friendly_name": "HYBRELLIA Consommation CH",
+   "@friendly_name": "HYBRELLIA Consommation de gaz chauffage",
    "@icon": "mdi:radiator",
    "@state_class": "total_increasing",
@@ -213,7 +199,7 @@
    "state": "3965.0"
   },
-  "sensor.hybrellia_consommation_eau_chaude": {
+  "sensor.hybrellia_consommation_de_gaz_eau_chaude": {
    "@device_class": "energy",
-   "@friendly_name": "HYBRELLIA Consommation eau chaude",
+   "@friendly_name": "HYBRELLIA Consommation de gaz eau chaude",
    "@icon": "mdi:faucet",
    "@state_class": "total_increasing",
@@ -221,7 +207,7 @@
    "state": "3881.0"
   },
-  "sensor.hybrellia_consommation_totale": {
+  "sensor.hybrellia_consommation_de_gaz_totale": {
    "@device_class": "energy",
-   "@friendly_name": "HYBRELLIA Consommation Totale",
+   "@friendly_name": "HYBRELLIA Consommation de gaz totale",
    "@icon": "mdi:water-boiler",
    "@state_class": "total_increasing",
@@ -229,4 +215,18 @@
    "state": "7.846"
   },
+  "sensor.hybrellia_consommation_electrique_chauffage": {
+   "@device_class": "energy",
+   "@friendly_name": "HYBRELLIA Consommation électrique chauffage",
+   "@state_class": "total_increasing",
+   "@unit_of_measurement": "kWh",
+   "state": "2977.806"
+  },
+  "sensor.hybrellia_consommation_electrique_eau_chaude": {
+   "@device_class": "energy",
+   "@friendly_name": "HYBRELLIA Consommation électrique eau chaude",
+   "@state_class": "total_increasing",
+   "@unit_of_measurement": "kWh",
+   "state": "17.08"
+  },
   "sensor.hybrellia_dernier_changement_rapporte": {
    "@device_class": "timestamp",
@@ -249,9 +249,4 @@
    "state": "TEST"
   },
-  "sensor.hybrellia_numero_de_produit": {
-   "@friendly_name": "HYBRELLIA Numéro de Produit",
-   "@icon": "mdi:tag",
-   "state": "TEST"
-  },
   "sensor.hybrellia_numero_de_serie": {
    "@friendly_name": "HYBRELLIA Numéro de Série",
@@ -259,4 +254,9 @@
    "state": "TEST"
   },
+  "sensor.hybrellia_numero_de_serie_de_l_appareil": {
+   "@friendly_name": "HYBRELLIA Numéro de série de l'appareil",
+   "@icon": "mdi:tag",
+   "state": "TEST"
+  },
   "sensor.hybrellia_signal_wifi": {
    "@device_class": "signal_strength",
@@ -267,7 +267,7 @@
    "state": "-66.0"
   },
-  "sensor.hybrellia_temp_chaudiere": {
-   "@device_class": "temperature",
-   "@friendly_name": "HYBRELLIA Temp. chaudière",
+  "sensor.hybrellia_temp_de_depart_d_eau": {
+   "@device_class": "temperature",
+   "@friendly_name": "HYBRELLIA Temp. de départ d'eau",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
@@ -289,5 +289,5 @@
  },
  "hybrellia-bis (HYBRELLIA)": {
-  "binary_sensor.hybrellia_cozytouch": {
+  "binary_sensor.hybrellia_cozytouch_2": {
    "@consecutive_failures": 0,
    "@device_class": "connectivity",
@@ -341,14 +341,14 @@
    "state": "0.0"
   },
-  "sensor.hybrellia_temp_chaudiere_2": {
-   "@device_class": "temperature",
-   "@friendly_name": "HYBRELLIA Temp. chaudière",
+  "sensor.hybrellia_temp_de_depart_d_eau_2": {
+   "@device_class": "temperature",
+   "@friendly_name": "HYBRELLIA Temp. de départ d'eau",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
    "state": "31.2"
   },
-  "sensor.hybrellia_temp_echappement": {
-   "@device_class": "temperature",
-   "@friendly_name": "HYBRELLIA Temp. échappement",
+  "sensor.hybrellia_temp_de_retour_d_eau": {
+   "@device_class": "temperature",
+   "@friendly_name": "HYBRELLIA Temp. de retour d'eau",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
```

</details>

### naema_micro

Pages : `naema_3_micro_25.png`

<details>
<summary>States : 87 lines of diff</summary>

```diff
--- before
+++ after
@@ -152,7 +152,7 @@
    "state": "OK"
   },
-  "sensor.naema_3_micro_25_consommation_ch": {
+  "sensor.naema_3_micro_25_consommation_de_gaz_chauffage": {
    "@device_class": "energy",
-   "@friendly_name": "NAEMA 3 MICRO 25 Consommation CH",
+   "@friendly_name": "NAEMA 3 MICRO 25 Consommation de gaz chauffage",
    "@icon": "mdi:radiator",
    "@state_class": "total_increasing",
@@ -160,7 +160,7 @@
    "state": "1028.0"
   },
-  "sensor.naema_3_micro_25_consommation_eau_chaude": {
+  "sensor.naema_3_micro_25_consommation_de_gaz_eau_chaude": {
    "@device_class": "energy",
-   "@friendly_name": "NAEMA 3 MICRO 25 Consommation eau chaude",
+   "@friendly_name": "NAEMA 3 MICRO 25 Consommation de gaz eau chaude",
    "@icon": "mdi:faucet",
    "@state_class": "total_increasing",
@@ -168,7 +168,7 @@
    "state": "126.0"
   },
-  "sensor.naema_3_micro_25_consommation_totale": {
+  "sensor.naema_3_micro_25_consommation_de_gaz_totale": {
    "@device_class": "energy",
-   "@friendly_name": "NAEMA 3 MICRO 25 Consommation Totale",
+   "@friendly_name": "NAEMA 3 MICRO 25 Consommation de gaz totale",
    "@icon": "mdi:water-boiler",
    "@state_class": "total_increasing",
@@ -266,16 +266,16 @@
    "state": "0"
   },
-  "sensor.naema_3_micro_25_numero_de_produit": {
-   "@friendly_name": "NAEMA 3 MICRO 25 Numéro de Produit",
-   "@icon": "mdi:tag",
-   "state": "TEST"
-  },
-  "sensor.naema_3_micro_25_numero_de_produit_2": {
-   "@friendly_name": "NAEMA 3 MICRO 25 Numéro de Produit",
-   "@icon": "mdi:tag",
-   "state": "TEST"
-  },
   "sensor.naema_3_micro_25_numero_de_serie": {
    "@friendly_name": "NAEMA 3 MICRO 25 Numéro de Série",
+   "@icon": "mdi:tag",
+   "state": "TEST"
+  },
+  "sensor.naema_3_micro_25_numero_de_serie_de_l_appareil": {
+   "@friendly_name": "NAEMA 3 MICRO 25 Numéro de série de l'appareil",
+   "@icon": "mdi:tag",
+   "state": "TEST"
+  },
+  "sensor.naema_3_micro_25_numero_de_serie_principal": {
+   "@friendly_name": "NAEMA 3 MICRO 25 Numéro de série principal",
    "@icon": "mdi:tag",
    "state": "TEST"
@@ -302,17 +302,17 @@
    "state": "-48.0"
   },
-  "sensor.naema_3_micro_25_temp_chaudiere": {
-   "@device_class": "temperature",
-   "@friendly_name": "NAEMA 3 MICRO 25 Temp. chaudière",
+  "sensor.naema_3_micro_25_temp_consigne": {
+   "@device_class": "temperature",
+   "@friendly_name": "NAEMA 3 MICRO 25 Temp. consigne",
+   "@state_class": "measurement",
+   "@unit_of_measurement": "°C",
+   "state": "20.0"
+  },
+  "sensor.naema_3_micro_25_temp_de_depart_d_eau": {
+   "@device_class": "temperature",
+   "@friendly_name": "NAEMA 3 MICRO 25 Temp. de départ d'eau",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
    "state": "18.0"
-  },
-  "sensor.naema_3_micro_25_temp_consigne": {
-   "@device_class": "temperature",
-   "@friendly_name": "NAEMA 3 MICRO 25 Temp. consigne",
-   "@state_class": "measurement",
-   "@unit_of_measurement": "°C",
-   "state": "20.0"
   },
   "sensor.naema_3_micro_25_temp_eau_chaude": {
```

</details>

### aqueo

Pages : `aqueo_aci_hyb_vm_150l_2200m.png`

<details>
<summary>States : 26 lines of diff</summary>

```diff
--- before
+++ after
@@ -115,11 +115,4 @@
    "state": "50.0"
   },
-  "sensor.aqueo_aci_hyb_vm_150l_2200m_consommation": {
-   "@device_class": "energy",
-   "@friendly_name": "AQUEO ACI HYB VM 150L 2200M Consommation",
-   "@state_class": "total_increasing",
-   "@unit_of_measurement": "kWh",
-   "state": "3185.341"
-  },
   "sensor.aqueo_aci_hyb_vm_150l_2200m_consommation_eau": {
    "@device_class": "water",
@@ -129,4 +122,11 @@
    "@unit_of_measurement": "L",
    "state": "33637.0"
+  },
+  "sensor.aqueo_aci_hyb_vm_150l_2200m_consommation_electrique_eau_chaude": {
+   "@device_class": "energy",
+   "@friendly_name": "AQUEO ACI HYB VM 150L 2200M Consommation électrique eau chaude",
+   "@state_class": "total_increasing",
+   "@unit_of_measurement": "kWh",
+   "state": "3185.341"
   },
   "sensor.aqueo_aci_hyb_vm_150l_2200m_dernier_changement_rapporte": {
```

</details>
