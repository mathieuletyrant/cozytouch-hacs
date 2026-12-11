# [Bug] A Kelud logs four "does not generate unique IDs" errors at every start (2026.12.4)

ogmdev :

## What happens

At every start of Home Assistant, a Kelud towel rail logs four errors:

    ERROR (MainThread) [homeassistant.components.datetime] Platform cozytouch does not generate unique IDs. ID <subentry>_0 already exists - ignoring datetime.seche_serviettes_absence_debut
    ERROR (MainThread) [homeassistant.components.datetime] Platform cozytouch does not generate unique IDs. ID <subentry>_1 already exists - ignoring datetime.seche_serviettes_absence_fin
    ERROR (MainThread) [homeassistant.components.sensor] Platform cozytouch does not generate unique IDs. ID <subentry>_0 already exists - ignoring sensor.seche_serviettes_absence_debut
    ERROR (MainThread) [homeassistant.components.sensor] Platform cozytouch does not generate unique IDs. ID <subentry>_1 already exists - ignoring sensor.seche_serviettes_absence_fin

## Why

The Kelud reports the absence window twice, as `away_mode` (222) and as `away_mode` (100260). On gduteil/cozytouch, fc73518 (2026-10-07) made `away_mode` (100260) name `away_mode` (222) as its duplicate, the way `away_mode` (226) does. #202 brought the rest of that commit here but not that row, so `away_mode` (100260) builds a second start/end pair under the same unique ids.

The Riva 5 family fixture (#233) reports the same two ids: started with `scripts/test_ha/run.py`, it logs eight of these errors, four per radiator. The `cozytouch_cloud` branch (#240) has the same row without the duplicate.

## Device and versions

- Kelud Etroit 500 W white (`KELUD ETROIT 0500W BLC`, model 1385), behind a FLAT/S4 IOTHUB gateway
- Home Assistant 2026.12.2 (Docker)
- cozytouch-hacs 2026.12.4

With the duplicate restored on `away_mode` (100260) in a local copy of 2026.12.4, the four errors are gone. I have a fix with a test ready, and can open the pull request.


---

mathieuletyrant :

Thanks!
Will be available in the next release :)
