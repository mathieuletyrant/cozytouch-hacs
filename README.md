## Device families, before and after

Integration at `ff64088` (before) against `49a99a8` + uncommitted changes (after), Home Assistant 2026.11.1, fake cloud.

| Family | Kind | What it is | Pages | Verdict |
| ------ | ---- | ---------- | ----- | ------- |
| `navizone` | Air conditioner | HUB Navizone (1758) and three ducted rooms (557-559), the maintainer's own | 7 | identical |
| `takao` | Air conditioner | Hub IO Atlantic (2449) and three Takao M2 split rooms, issue #246 | 7 | identical |
| `murao` | Air conditioner | Hub IO Atlantic (2449) and two Murao Access split rooms, issue #224 | 5 | identical |
| `sauter_radiators` | Radiator | Hub IO Sauter (2447) and ten rooms of Sauter radiators (Malao, Ipala, Alutu), issue #237 | 22 | identical |
| `divali_neo` | Radiator | HUB Atlantic Cozytouch (1457) and two rooms of Divali Neo radiators on the lifestyle program, a consumption series per room, issue #291 | 6 | identical |
| `riva` | Radiator | Two Thermor Riva 5 radiators (1560) on their own, issue #233 | 4 | **changed** : 6 page(s), states |
| `alfea_s` | Heat pump | Alfea Excellia S heat pump (1691), water circuits and room, issue #110 | 6 | identical |
| `extensa_s_duo` | Heat pump, hot-water tank, towel rail | Alfea Extensa S Duo heat pump (2303) over Magellan, its water circuit, room and tank (1376), and a MARAPI 2 towel rail (2416), issue #298 | 10 | identical |
| `alfea_duo` | Heat pump, hot-water tank | Alfea Excellia Duo AI (73) over Overkiz : heat pump, tank, heating and cooling zone, issue #229 | 6 | identical |
| `alfea_extensa` | Heat pump | PassAPC heat pump and zone over Overkiz, on an account with no Magellan device, a tester's dump | 4 | identical |
| `naema` | Boiler, hot-water tank, towel rail | Naema 2 Duo 35 boiler (64), tank and zone, and a towel dryer, over Overkiz, issue #252 | 6 | identical |
| `pagosa` | Water heater | Sauter Pagosa 270 L thermodynamic water heater and its energy meter over Overkiz, on an account with no Magellan device | 2 | identical |
| `aeromax` | Water heater, heat pump | Thermor Aéromax VMC 4 200 L thermodynamic water heater, its energy meter, and an Alfea Excellia AI heat pump with one zone, all over Overkiz, issue #333 | 7 | identical |
| `duralis` | Water heater | Atlantic Duralis ACI HYB water heater (393) with consumption, synthetic | 2 | identical |
| `calypso` | Water heater | Calypso Split thermodynamic water heater (1369) beside a Hub IO Sauter, issue #68 | 12 | identical |
| `thermostat` | Thermostat | CozyBox (2449), a room (557) holding an occupancy program and its connected thermostat (1505), issue #278 | 4 | identical |
| `naviclim` | Air conditioner | Naviclim (556), five Takao M2 rooms (557-561) and their nine units (562-570) | 19 | identical |
| `doris` | Towel rail | Atlantic Doris 2000 W towel rail (1577) on its own Wi-Fi | 2 | identical |
| `hybrellia` | Hybrid heat pump, hot-water tank | Hybrellia hybrid heat pump (2145, 2146) over Magellan, its room and tank (1376) | 6 | identical |
| `naema_micro` | Boiler | Naema 3 Micro 25 gas boiler (1444) over Magellan | 2 | identical |
| `aqueo` | Water heater | Atlantic Aqueo ACI HYB 150 L water heater (390) | 2 | identical |

### riva

Pages : `riva_5_0750w_blc_bri--climate_riva_5_0750w_blc_bri_chauffage.png`, `riva_5_0750w_blc_bri--climate_riva_5_0750w_blc_bri_chauffage_2.png`, `riva_5_0750w_blc_bri-bis--climate_riva_5_0750w_blc_bri_chauffage.png`, `riva_5_0750w_blc_bri-bis--climate_riva_5_0750w_blc_bri_chauffage_2.png`, `riva_5_0750w_blc_bri-bis.png`, `riva_5_0750w_blc_bri.png`

<details>
<summary>States : 506 lines of diff</summary>

```diff
--- before
+++ after
@@ -10,22 +10,22 @@
    "state": "on"
   },
-  "binary_sensor.riva_5_0750w_blc_bri_disponible_2": {
+  "binary_sensor.riva_5_0750w_blc_bri_disponible": {
    "@device_class": "connectivity",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Disponible",
    "state": "on"
   },
-  "calendar.riva_5_0750w_blc_bri_programme_chauffage_2": {
+  "calendar.riva_5_0750w_blc_bri_programme_chauffage": {
    "@all_day": false,
    "@description": "",
-   "@end_time": "2027-01-01 18:00:00",
+   "@end_time": "2027-01-02 07:00:00",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Programme Chauffage",
    "@location": "",
-   "@message": "15.5 °C",
+   "@message": "17 °C",
    "@start_time": "2027-01-01 09:00:00",
    "@supported_features": 7,
    "state": "on"
   },
-  "climate.riva_5_0750w_blc_bri_chauffage_2": {
-   "@current_temperature": 7.5,
+  "climate.riva_5_0750w_blc_bri_chauffage": {
+   "@current_temperature": 8.8,
    "@friendly_name": "RIVA 5 0750W BLC BRI  Chauffage",
    "@hvac_action": "idle",
@@ -46,19 +46,19 @@
    "@supported_features": 401,
    "@target_temp_step": 0.5,
-   "@temperature": 15.5,
+   "@temperature": 17.0,
    "@temperature_unit": "°C",
    "state": "heat"
   },
-  "datetime.riva_5_0750w_blc_bri_absence_debut_2": {
+  "datetime.riva_5_0750w_blc_bri_absence_debut": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Absence Début",
    "@icon": "mdi:airplane-takeoff",
    "state": "2026-10-01T08:51:23+00:00"
   },
-  "datetime.riva_5_0750w_blc_bri_absence_fin_2": {
+  "datetime.riva_5_0750w_blc_bri_absence_fin": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Absence Fin",
    "@icon": "mdi:airplane-landing",
    "state": "2026-12-26T15:00:00+00:00"
   },
-  "number.riva_5_0750w_blc_bri_temp_absence_2": {
+  "number.riva_5_0750w_blc_bri_temp_absence": {
    "@device_class": "temperature",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Temp. absence",
@@ -70,5 +70,5 @@
    "state": "7.0"
   },
-  "number.riva_5_0750w_blc_bri_temp_consigne_2": {
+  "number.riva_5_0750w_blc_bri_temp_consigne": {
    "@device_class": "temperature",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Temp. consigne",
@@ -78,7 +78,7 @@
    "@step": 0.5,
    "@unit_of_measurement": "°C",
-   "state": "15.5"
-  },
-  "select.riva_5_0750w_blc_bri_derogation_duree_2": {
+   "state": "17.0"
+  },
+  "select.riva_5_0750w_blc_bri_derogation_duree": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Dérogation — durée",
    "@icon": "mdi:clock-outline",
@@ -111,5 +111,5 @@
    "state": "24:00"
   },
-  "select.riva_5_0750w_blc_bri_type_de_boost_2": {
+  "select.riva_5_0750w_blc_bri_type_de_boost": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Type de boost",
    "@icon": "mdi:fan",
@@ -120,10 +120,10 @@
    "state": "drying"
   },
-  "sensor.riva_5_0750w_blc_bri_absence_3": {
+  "sensor.riva_5_0750w_blc_bri_absence": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Absence",
    "@icon": "mdi:airplane",
    "state": "on"
   },
-  "sensor.riva_5_0750w_blc_bri_absence_4": {
+  "sensor.riva_5_0750w_blc_bri_absence_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Absence",
    "@icon": "mdi:airplane",
@@ -131,20 +131,20 @@
    "state": "on"
   },
-  "sensor.riva_5_0750w_blc_bri_absence_debut_2": {
+  "sensor.riva_5_0750w_blc_bri_absence_debut": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Absence Début",
    "@icon": "mdi:airplane-takeoff",
    "state": "10:51 01/10/2026"
   },
-  "sensor.riva_5_0750w_blc_bri_absence_fin_2": {
+  "sensor.riva_5_0750w_blc_bri_absence_fin": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Absence Fin",
    "@icon": "mdi:airplane-landing",
    "state": "16:00 26/12/2026"
   },
-  "sensor.riva_5_0750w_blc_bri_anticipation_du_programme_2": {
+  "sensor.riva_5_0750w_blc_bri_anticipation_du_programme": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Anticipation du programme",
    "@icon": "mdi:clock-fast",
    "state": "off"
   },
-  "sensor.riva_5_0750w_blc_bri_chauffage_2": {
+  "sensor.riva_5_0750w_blc_bri_chauffage": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Chauffage",
    "@icon": "mdi:heating-coil",
@@ -152,26 +152,26 @@
    "state": "heat"
   },
-  "sensor.riva_5_0750w_blc_bri_consommation_electrique_chauffage_2": {
+  "sensor.riva_5_0750w_blc_bri_consommation_electrique_chauffage": {
    "@device_class": "energy",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Consommation électrique chauffage",
    "@state_class": "total_increasing",
    "@unit_of_measurement": "kWh",
-   "state": "807.172"
-  },
-  "sensor.riva_5_0750w_blc_bri_dernier_changement_rapporte_2": {
+   "state": "853.511"
+  },
+  "sensor.riva_5_0750w_blc_bri_dernier_changement_rapporte": {
    "@device_class": "timestamp",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Dernier changement rapporté",
-   "state": "2026-11-26T09:01:40+00:00"
-  },
-  "sensor.riva_5_0750w_blc_bri_derniere_synchronisation_2": {
+   "state": "2026-11-26T10:00:27+00:00"
+  },
+  "sensor.riva_5_0750w_blc_bri_derniere_synchronisation": {
    "@device_class": "timestamp",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Dernière synchronisation",
    "state": "<now>"
   },
-  "sensor.riva_5_0750w_blc_bri_derogation_en_cours_2": {
+  "sensor.riva_5_0750w_blc_bri_derogation_en_cours": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Dérogation en cours",
    "state": "off"
   },
-  "sensor.riva_5_0750w_blc_bri_derogation_temps_restant_2": {
+  "sensor.riva_5_0750w_blc_bri_derogation_temps_restant": {
    "@device_class": "duration",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Dérogation — temps restant",
@@ -181,5 +181,5 @@
    "state": "0.0"
   },
-  "sensor.riva_5_0750w_blc_bri_etat_de_chauffe_2": {
+  "sensor.riva_5_0750w_blc_bri_etat_de_chauffe": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  État de chauffe",
    "@icon": "mdi:heat-wave",
@@ -187,30 +187,30 @@
    "state": "off"
   },
-  "sensor.riva_5_0750w_blc_bri_fuseau_horaire_2": {
+  "sensor.riva_5_0750w_blc_bri_fuseau_horaire": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Fuseau Horaire",
    "@icon": "mdi:map-clock-outline",
    "state": "GMT+1"
   },
-  "sensor.riva_5_0750w_blc_bri_mode_boost_2": {
+  "sensor.riva_5_0750w_blc_bri_mode_boost": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Mode Boost",
    "@icon": "mdi:heat-wave",
    "state": "off"
   },
-  "sensor.riva_5_0750w_blc_bri_mode_prog_2": {
+  "sensor.riva_5_0750w_blc_bri_mode_prog": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Mode Prog",
    "@icon": "mdi:clock-outline",
    "state": "on"
   },
-  "sensor.riva_5_0750w_blc_bri_modele_2": {
+  "sensor.riva_5_0750w_blc_bri_modele": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Modèle",
    "@icon": "mdi:tag",
    "state": "TEST"
   },
-  "sensor.riva_5_0750w_blc_bri_numero_de_serie_principal_2": {
+  "sensor.riva_5_0750w_blc_bri_numero_de_serie_principal": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Numéro de série principal",
    "@icon": "mdi:tag",
    "state": "TEST"
   },
-  "sensor.riva_5_0750w_blc_bri_signal_wifi_2": {
+  "sensor.riva_5_0750w_blc_bri_signal_wifi": {
    "@device_class": "signal_strength",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Signal Wifi",
@@ -218,24 +218,24 @@
    "@state_class": "measurement",
    "@unit_of_measurement": "dB",
-   "state": "-47.0"
-  },
-  "sensor.riva_5_0750w_blc_bri_temp_de_la_piece_2": {
+   "state": "-36.0"
+  },
+  "sensor.riva_5_0750w_blc_bri_temp_de_la_piece": {
    "@device_class": "temperature",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
-   "state": "7.5"
-  },
-  "sensor.riva_5_0750w_blc_bri_version_2": {
+   "state": "8.76"
+  },
+  "sensor.riva_5_0750w_blc_bri_version": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Version",
    "@icon": "mdi:tag",
    "state": "1.2.4"
   },
-  "sensor.riva_5_0750w_blc_bri_zone_1_2": {
+  "sensor.riva_5_0750w_blc_bri_zone_1": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Zone 1",
    "@icon": "mdi:home-floor-1",
-   "state": "Pièce 1"
-  },
-  "switch.riva_5_0750w_blc_bri_absence_2": {
+   "state": "Pièce 2"
+  },
+  "switch.riva_5_0750w_blc_bri_absence": {
    "@device_class": "switch",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Absence",
@@ -243,5 +243,5 @@
    "state": "on"
   },
-  "switch.riva_5_0750w_blc_bri_anticipation_du_programme_2": {
+  "switch.riva_5_0750w_blc_bri_anticipation_du_programme": {
    "@device_class": "switch",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Anticipation du programme",
@@ -249,5 +249,5 @@
    "state": "off"
   },
-  "switch.riva_5_0750w_blc_bri_mode_boost_2": {
+  "switch.riva_5_0750w_blc_bri_mode_boost": {
    "@device_class": "switch",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Mode Boost",
@@ -255,5 +255,5 @@
    "state": "off"
   },
-  "switch.riva_5_0750w_blc_bri_mode_prog_2": {
+  "switch.riva_5_0750w_blc_bri_mode_prog": {
    "@device_class": "switch",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Mode Prog",
@@ -272,22 +272,22 @@
    "state": "on"
   },
-  "binary_sensor.riva_5_0750w_blc_bri_disponible": {
+  "binary_sensor.riva_5_0750w_blc_bri_disponible_2": {
    "@device_class": "connectivity",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Disponible",
    "state": "on"
   },
-  "calendar.riva_5_0750w_blc_bri_programme_chauffage": {
+  "calendar.riva_5_0750w_blc_bri_programme_chauffage_2": {
    "@all_day": false,
    "@description": "",
-   "@end_time": "2027-01-02 07:00:00",
+   "@end_time": "2027-01-01 18:00:00",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Programme Chauffage",
    "@location": "",
-   "@message": "17 °C",
+   "@message": "15.5 °C",
    "@start_time": "2027-01-01 09:00:00",
    "@supported_features": 7,
    "state": "on"
   },
-  "climate.riva_5_0750w_blc_bri_chauffage": {
-   "@current_temperature": 8.8,
+  "climate.riva_5_0750w_blc_bri_chauffage_2": {
+   "@current_temperature": 7.5,
    "@friendly_name": "RIVA 5 0750W BLC BRI  Chauffage",
    "@hvac_action": "idle",
@@ -308,19 +308,19 @@
    "@supported_features": 401,
    "@target_temp_step": 0.5,
-   "@temperature": 17.0,
+   "@temperature": 15.5,
    "@temperature_unit": "°C",
    "state": "heat"
   },
-  "datetime.riva_5_0750w_blc_bri_absence_debut": {
+  "datetime.riva_5_0750w_blc_bri_absence_debut_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Absence Début",
    "@icon": "mdi:airplane-takeoff",
    "state": "2026-10-01T08:51:23+00:00"
   },
-  "datetime.riva_5_0750w_blc_bri_absence_fin": {
+  "datetime.riva_5_0750w_blc_bri_absence_fin_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Absence Fin",
    "@icon": "mdi:airplane-landing",
    "state": "2026-12-26T15:00:00+00:00"
   },
-  "number.riva_5_0750w_blc_bri_temp_absence": {
+  "number.riva_5_0750w_blc_bri_temp_absence_2": {
    "@device_class": "temperature",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Temp. absence",
@@ -332,5 +332,5 @@
    "state": "7.0"
   },
-  "number.riva_5_0750w_blc_bri_temp_consigne": {
+  "number.riva_5_0750w_blc_bri_temp_consigne_2": {
    "@device_class": "temperature",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Temp. consigne",
@@ -340,7 +340,7 @@
    "@step": 0.5,
    "@unit_of_measurement": "°C",
-   "state": "17.0"
-  },
-  "select.riva_5_0750w_blc_bri_derogation_duree": {
+   "state": "15.5"
+  },
+  "select.riva_5_0750w_blc_bri_derogation_duree_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Dérogation — durée",
    "@icon": "mdi:clock-outline",
@@ -373,5 +373,5 @@
    "state": "24:00"
   },
-  "select.riva_5_0750w_blc_bri_type_de_boost": {
+  "select.riva_5_0750w_blc_bri_type_de_boost_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Type de boost",
    "@icon": "mdi:fan",
@@ -382,10 +382,10 @@
    "state": "drying"
   },
-  "sensor.riva_5_0750w_blc_bri_absence": {
+  "sensor.riva_5_0750w_blc_bri_absence_3": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Absence",
    "@icon": "mdi:airplane",
    "state": "on"
   },
-  "sensor.riva_5_0750w_blc_bri_absence_2": {
+  "sensor.riva_5_0750w_blc_bri_absence_4": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Absence",
    "@icon": "mdi:airplane",
@@ -393,20 +393,20 @@
    "state": "on"
   },
-  "sensor.riva_5_0750w_blc_bri_absence_debut": {
+  "sensor.riva_5_0750w_blc_bri_absence_debut_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Absence Début",
    "@icon": "mdi:airplane-takeoff",
    "state": "10:51 01/10/2026"
   },
-  "sensor.riva_5_0750w_blc_bri_absence_fin": {
+  "sensor.riva_5_0750w_blc_bri_absence_fin_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Absence Fin",
    "@icon": "mdi:airplane-landing",
    "state": "16:00 26/12/2026"
   },
-  "sensor.riva_5_0750w_blc_bri_anticipation_du_programme": {
+  "sensor.riva_5_0750w_blc_bri_anticipation_du_programme_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Anticipation du programme",
    "@icon": "mdi:clock-fast",
    "state": "off"
   },
-  "sensor.riva_5_0750w_blc_bri_chauffage": {
+  "sensor.riva_5_0750w_blc_bri_chauffage_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Chauffage",
    "@icon": "mdi:heating-coil",
@@ -414,26 +414,26 @@
    "state": "heat"
   },
-  "sensor.riva_5_0750w_blc_bri_consommation_electrique_chauffage": {
+  "sensor.riva_5_0750w_blc_bri_consommation_electrique_chauffage_2": {
    "@device_class": "energy",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Consommation électrique chauffage",
    "@state_class": "total_increasing",
    "@unit_of_measurement": "kWh",
-   "state": "853.511"
-  },
-  "sensor.riva_5_0750w_blc_bri_dernier_changement_rapporte": {
+   "state": "807.172"
+  },
+  "sensor.riva_5_0750w_blc_bri_dernier_changement_rapporte_2": {
    "@device_class": "timestamp",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Dernier changement rapporté",
-   "state": "2026-11-26T10:00:27+00:00"
-  },
-  "sensor.riva_5_0750w_blc_bri_derniere_synchronisation": {
+   "state": "2026-11-26T09:01:40+00:00"
+  },
+  "sensor.riva_5_0750w_blc_bri_derniere_synchronisation_2": {
    "@device_class": "timestamp",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Dernière synchronisation",
    "state": "<now>"
   },
-  "sensor.riva_5_0750w_blc_bri_derogation_en_cours": {
+  "sensor.riva_5_0750w_blc_bri_derogation_en_cours_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Dérogation en cours",
    "state": "off"
   },
-  "sensor.riva_5_0750w_blc_bri_derogation_temps_restant": {
+  "sensor.riva_5_0750w_blc_bri_derogation_temps_restant_2": {
    "@device_class": "duration",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Dérogation — temps restant",
@@ -443,5 +443,5 @@
    "state": "0.0"
   },
-  "sensor.riva_5_0750w_blc_bri_etat_de_chauffe": {
+  "sensor.riva_5_0750w_blc_bri_etat_de_chauffe_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  État de chauffe",
    "@icon": "mdi:heat-wave",
@@ -449,30 +449,30 @@
    "state": "off"
   },
-  "sensor.riva_5_0750w_blc_bri_fuseau_horaire": {
+  "sensor.riva_5_0750w_blc_bri_fuseau_horaire_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Fuseau Horaire",
    "@icon": "mdi:map-clock-outline",
    "state": "GMT+1"
   },
-  "sensor.riva_5_0750w_blc_bri_mode_boost": {
+  "sensor.riva_5_0750w_blc_bri_mode_boost_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Mode Boost",
    "@icon": "mdi:heat-wave",
    "state": "off"
   },
-  "sensor.riva_5_0750w_blc_bri_mode_prog": {
+  "sensor.riva_5_0750w_blc_bri_mode_prog_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Mode Prog",
    "@icon": "mdi:clock-outline",
    "state": "on"
   },
-  "sensor.riva_5_0750w_blc_bri_modele": {
+  "sensor.riva_5_0750w_blc_bri_modele_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Modèle",
    "@icon": "mdi:tag",
    "state": "TEST"
   },
-  "sensor.riva_5_0750w_blc_bri_numero_de_serie_principal": {
+  "sensor.riva_5_0750w_blc_bri_numero_de_serie_principal_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Numéro de série principal",
    "@icon": "mdi:tag",
    "state": "TEST"
   },
-  "sensor.riva_5_0750w_blc_bri_signal_wifi": {
+  "sensor.riva_5_0750w_blc_bri_signal_wifi_2": {
    "@device_class": "signal_strength",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Signal Wifi",
@@ -480,24 +480,24 @@
    "@state_class": "measurement",
    "@unit_of_measurement": "dB",
-   "state": "-36.0"
-  },
-  "sensor.riva_5_0750w_blc_bri_temp_de_la_piece": {
+   "state": "-47.0"
+  },
+  "sensor.riva_5_0750w_blc_bri_temp_de_la_piece_2": {
    "@device_class": "temperature",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Temp. de la pièce",
    "@state_class": "measurement",
    "@unit_of_measurement": "°C",
-   "state": "8.76"
-  },
-  "sensor.riva_5_0750w_blc_bri_version": {
+   "state": "7.5"
+  },
+  "sensor.riva_5_0750w_blc_bri_version_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Version",
    "@icon": "mdi:tag",
    "state": "1.2.4"
   },
-  "sensor.riva_5_0750w_blc_bri_zone_1": {
+  "sensor.riva_5_0750w_blc_bri_zone_1_2": {
    "@friendly_name": "RIVA 5 0750W BLC BRI  Zone 1",
    "@icon": "mdi:home-floor-1",
-   "state": "Pièce 2"
-  },
-  "switch.riva_5_0750w_blc_bri_absence": {
+   "state": "Pièce 1"
+  },
+  "switch.riva_5_0750w_blc_bri_absence_2": {
    "@device_class": "switch",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Absence",
@@ -505,5 +505,5 @@
    "state": "on"
   },
-  "switch.riva_5_0750w_blc_bri_anticipation_du_programme": {
+  "switch.riva_5_0750w_blc_bri_anticipation_du_programme_2": {
    "@device_class": "switch",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Anticipation du programme",
@@ -511,5 +511,5 @@
    "state": "off"
   },
-  "switch.riva_5_0750w_blc_bri_mode_boost": {
+  "switch.riva_5_0750w_blc_bri_mode_boost_2": {
    "@device_class": "switch",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Mode Boost",
@@ -517,5 +517,5 @@
    "state": "off"
   },
-  "switch.riva_5_0750w_blc_bri_mode_prog": {
+  "switch.riva_5_0750w_blc_bri_mode_prog_2": {
    "@device_class": "switch",
    "@friendly_name": "RIVA 5 0750W BLC BRI  Mode Prog",
```

</details>
