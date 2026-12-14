## Device families, before and after

Integration at `3e0d074` (before) against `20996de` + uncommitted changes (after), Home Assistant 2026.11.1, fake cloud.

| Family | What it is | Pages | Verdict |
| ------ | ---------- | ----- | ------- |
| `navizone` | HUB Navizone (1758) and three ducted rooms (557-559), the maintainer's own | 7 | **changed** : states |
| `takao` | Hub IO Atlantic (2449) and three Takao M2 split rooms, issue #246 | 7 | **changed** : states |
| `murao` | Hub IO Atlantic (2449) and two Murao Access split rooms, issue #224 | 5 | **changed** : states |
| `sauter_radiators` | Hub IO Sauter (2447) and ten rooms of Sauter radiators (Malao, Ipala, Alutu), issue #237 | 22 | **changed** : states |
| `divali_neo` | HUB Atlantic Cozytouch (1457) and two rooms of Divali Neo radiators on the lifestyle program, a consumption series per room, issue #291 | 6 | **changed** : states |
| `riva` | Two Thermor Riva 5 radiators (1560) on their own, issue #233 | 4 | **changed** : states |
| `alfea_s` | Alfea Excellia S heat pump (1691), water circuits and room, issue #110 | 6 | **changed** : states |
| `extensa_s_duo` | Alfea Extensa S Duo heat pump (2303) over Magellan, its water circuit, room and tank (1376), and a MARAPI 2 towel rail (2416), issue #298 | 10 | **changed** : states |
| `alfea_duo` | Alfea Excellia Duo AI (73) over Overkiz : heat pump, tank, heating and cooling zone, issue #229 | 6 | identical |
| `alfea_extensa` | PassAPC heat pump and zone over Overkiz, on an account with no Magellan device, a tester's dump | 4 | identical |
| `naema` | Naema 2 Duo 35 boiler (64), tank and zone, and a towel dryer, over Overkiz, issue #252 | 6 | identical |
| `duralis` | Atlantic Duralis ACI HYB water heater (393) with consumption, synthetic | 2 | **changed** : states |
| `calypso` | Calypso Split thermodynamic water heater (1369) beside a Hub IO Sauter, issue #68 | 12 | **changed** : states |
| `thermostat` | CozyBox (2449), a room (557) holding an occupancy program and its connected thermostat (1505), issue #278 | 4 | **changed** : states |

### navizone

```diff
--- before
+++ after
@@ -2,6 +2,10 @@
  "hub (HUB Navizone)": {
   "binary_sensor.hub_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "HUB Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -73,6 +77,10 @@
  "room_0 (Room (Chambre parentale))": {
   "binary_sensor.room_0_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_0 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -320,6 +328,10 @@
  "room_1 (Room (Bureau))": {
   "binary_sensor.room_1_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_1 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -567,6 +579,10 @@
  "room_2 (Room (Chambre enfant))": {
   "binary_sensor.room_2_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_2 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
```

### takao

```diff
--- before
+++ after
@@ -2,6 +2,10 @@
  "cozybox (Hub IO Atlantic)": {
   "binary_sensor.cozybox_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "CozyBox Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -78,6 +82,10 @@
  "room_0 (Room (Pièce 1))": {
   "binary_sensor.room_0_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_0 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -324,6 +332,10 @@
  "room_1 (Room (Pièce 3))": {
   "binary_sensor.room_1_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_1 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -570,6 +582,10 @@
  "room_2 (Room (Pièce 2))": {
   "binary_sensor.room_2_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_2 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
```

### murao

```diff
--- before
+++ after
@@ -2,6 +2,10 @@
  "cozybox (Hub IO Atlantic)": {
   "binary_sensor.cozybox_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "CozyBox Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -78,6 +82,10 @@
  "room_0 (Room (Pièce 2))": {
   "binary_sensor.room_0_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_0 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -312,6 +320,10 @@
  "room_1 (Room (Pièce 1))": {
   "binary_sensor.room_1_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_1 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
```

### sauter_radiators

```diff
--- before
+++ after
@@ -2,6 +2,10 @@
  "cozybox (Hub IO Sauter)": {
   "binary_sensor.cozybox_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "CozyBox Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -78,6 +82,10 @@
  "room_0 (Room (Pièce 1))": {
   "binary_sensor.room_0_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_0 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -287,6 +295,10 @@
  "room_1 (Room (Pièce 2))": {
   "binary_sensor.room_1_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_1 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -530,6 +542,10 @@
  "room_2 (Room (Pièce 3))": {
   "binary_sensor.room_2_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_2 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -773,6 +789,10 @@
  "room_3 (Room (Pièce 4))": {
   "binary_sensor.room_3_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_3 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -1007,6 +1027,10 @@
  "room_4 (Room (Pièce 5))": {
   "binary_sensor.room_4_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_4 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -1241,6 +1265,10 @@
  "room_5 (Room (Pièce 6))": {
   "binary_sensor.room_5_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_5 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -1441,6 +1469,10 @@
  "room_6 (Room (Pièce 7))": {
   "binary_sensor.room_6_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_6 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -1675,6 +1707,10 @@
  "room_7 (Room (Pièce 8))": {
   "binary_sensor.room_7_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_7 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -1909,6 +1945,10 @@
  "room_8 (Room (Pièce 9))": {
   "binary_sensor.room_8_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_8 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -2143,6 +2183,10 @@
  "room_9 (Room (Pièce 10))": {
   "binary_sensor.room_9_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_9 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
```

### divali_neo

```diff
--- before
+++ after
@@ -7,6 +7,10 @@
   },
   "binary_sensor.hub_cozytouch_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "HUB Cozytouch Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -78,6 +82,10 @@
  "room_0 (Room (Pièce 1))": {
   "binary_sensor.room_0_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_0 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -321,6 +329,10 @@
  "room_1 (Room (Pièce 2))": {
   "binary_sensor.room_1_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_1 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
```

### riva

```diff
--- before
+++ after
@@ -2,6 +2,10 @@
  "riva_5_0750w_blc_bri (RIVA 5 0750W BLC BRI)": {
   "binary_sensor.riva_5_0750w_blc_bri_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "RIVA 5 0750W BLC BRI  Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -251,6 +255,10 @@
  "riva_5_0750w_blc_bri-bis (RIVA 5 0750W BLC BRI)": {
   "binary_sensor.riva_5_0750w_blc_bri_cozytouch_2": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "RIVA 5 0750W BLC BRI  Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
```

### alfea_s

```diff
--- before
+++ after
@@ -2,6 +2,10 @@
  "alfea_excellia_s (ALFEA EXCELLIA S)": {
   "binary_sensor.alfea_excellia_s_cozytouch": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ALFEA EXCELLIA S Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -119,6 +123,10 @@
  "generator_0_default (Generator)": {
   "binary_sensor.generator_0_default_cozytouch": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "GENERATOR_0 DEFAULT Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -188,6 +196,10 @@
   },
   "binary_sensor.room_0_cozytouch": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_0 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -373,6 +385,10 @@
  "tesc_0_default (Water circuit (Pièce 1))": {
   "binary_sensor.tesc_0_default_cozytouch": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "TESC_0 DEFAULT Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -409,6 +425,10 @@
  "tesc_1_default (Water circuit (Pièce 2))": {
   "binary_sensor.tesc_1_default_cozytouch": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "TESC_1 DEFAULT Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
```

### extensa_s_duo

```diff
--- before
+++ after
@@ -2,6 +2,10 @@
  "alfea_extensa_s (Alfea Extensa S Duo)": {
   "binary_sensor.alfea_extensa_s_cozytouch_2": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "Alfea Extensa S Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -126,6 +130,10 @@
  "alfea_extensa_s-bis (Alfea Extensa S Duo)": {
   "binary_sensor.alfea_extensa_s_cozytouch": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "Alfea Extensa S Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -190,6 +198,10 @@
  "dhw_0_default (Domestic hot water)": {
   "binary_sensor.dhw_0_default_cozytouch": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "DHW_0 DEFAULT Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -327,6 +339,10 @@
   },
   "binary_sensor.marapi_2_750w_cozytouch": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "MARAPI 2 750W Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -610,6 +626,10 @@
   },
   "binary_sensor.room_0_cozytouch": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_0 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -830,6 +850,10 @@
  "tesc_0_default (Water circuit (Pièce 1))": {
   "binary_sensor.tesc_0_default_cozytouch": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "TESC_0 DEFAULT Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
```

### duralis

```diff
--- before
+++ after
@@ -68,6 +68,10 @@
   },
   "binary_sensor.water_heater_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "WATER_HEATER Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
```

### calypso

```diff
--- before
+++ after
@@ -2,6 +2,10 @@
  "calypso_split_vs_270l (Calypso SPLIT VS 270L)": {
   "binary_sensor.calypso_split_vs_270l_cozytouch": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "Calypso SPLIT VS 270L Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -279,6 +283,10 @@
  "cozybox (Hub IO Sauter)": {
   "binary_sensor.cozybox_cozytouch": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "CozyBox Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -360,6 +368,10 @@
   },
   "binary_sensor.discover_default_cozytouch": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "DISCOVER DEFAULT Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -460,6 +472,10 @@
  "room_0 (Room (Pièce 1))": {
   "binary_sensor.room_0_cozytouch": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_0 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -660,6 +676,10 @@
  "room_1 (Room (Pièce 2))": {
   "binary_sensor.room_1_cozytouch": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_1 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -860,6 +880,10 @@
  "room_2 (Room (Pièce 3))": {
   "binary_sensor.room_2_cozytouch": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_2 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -1060,6 +1084,10 @@
  "room_3 (Room (Pièce 4))": {
   "binary_sensor.room_3_cozytouch": {
-   "@device_class": "connectivity",
+   "@consecutive_failures": 0,
+   "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_3 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
```

### thermostat

```diff
--- before
+++ after
@@ -2,6 +2,10 @@
  "cozybox (Hub IO Atlantic)": {
   "binary_sensor.cozybox_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "CozyBox Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
@@ -78,6 +82,10 @@
  "room_0 (Room (Pièce 1))": {
   "binary_sensor.room_0_cozytouch": {
+   "@consecutive_failures": 0,
    "@device_class": "connectivity",
+   "@failing_since": null,
    "@friendly_name": "ROOM_0 Cozytouch",
+   "@last_error": null,
+   "@next_try_in": null,
    "state": "on"
   },
```
