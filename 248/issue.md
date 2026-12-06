# Maintenance: Home Assistant 2026.12 deprecation warnings (WaterHeaterEntity and DeviceInfo)

minimicro34 :

Hi Mathieu,

While testing Cozytouch with Home Assistant Core 2026.12.0, I noticed two categories of deprecation warnings in the logs.

Everything is working normally; this is a heads-up for future compatibility, not a functional bug.

I saw your previous compatibility work in #80 and #202. These newer warnings appear to concern different APIs.

Warning	Removal version
WaterHeaterEntity._attr_temperature_unit	HA 2027.11
Dictionary-style access/manipulation of DeviceInfo	HA 2027.12

I checked both main and the claude/cozytouch-cloud-domain branch for #240. Both still contain:

* water_heater.py: _attr_temperature_unit = UnitOfTemperature.CELSIUS
* hub.py, device_info_for(): construction of DeviceInfo followed by info.update(...).

The latter is one apparent candidate for the DeviceInfo warnings; other call sites may also need checking. This was a static code inspection, not a tested patch.

Environment when observed:

* Home Assistant Core: 2026.12.0
* Cozytouch: 2026.12.0
* HA OS: 18.5.rc1
* Supervisor: 2026.12.0

No urgency given the removal dates. I thought it might be useful to track these alongside the upcoming Cozytouch Cloud migration, while preserving compatibility with older supported HA versions.

Happy to test a future fix on my installation.

Thanks again! :)

---

mathieuletyrant :

Thanks for the heads-up! You were right, and there were a couple more (`DeviceInfo.keys()`, `DeviceInfo['name']`, and the water heater's temperatures). All are fixed in #249, still compatible with HA 2025.12. A test HA 2026.12.0 now logs no deprecation.

Want to try it? Install the beta **2026.12.1b248** from HACS (turn on *Show beta versions*), do a full restart, and check the logs for `cozytouch` + `deprecated`. Nothing should change for your devices.

---

mathieuletyrant :

Deployed on the new release :) 
Thanks
