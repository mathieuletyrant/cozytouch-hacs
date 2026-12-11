# [Question] Atlantic Takao M2 – Presence strategy and default temperature setpoints

minimicro34 :

Hi Mathieu,

While exploring the diagnostic entities on my three Atlantic Takao M2 Confort units (models 557, 558 and 559), I noticed two interesting things in the capability catalogue:

* Capability 100506 (ROOM_stUnoccupancyStrategyMode): switching between Comfort and HumanDetection correctly changes the HA preset to activity, but the temperature setpoint remains unchanged. These units do not have a physical presence detector.
* Capabilities 352–357: default heating and cooling setpoints for presence and absence, all declared with accessType: 3.

I read your documentation about the limitations of accessType, including capabilities that accept writes despite having no write bit.

Have you already investigated whether these six default setpoints can actually be modified?

Also, do you know whether the HumanDetection strategy has any practical effect on Takao units without an occupancy sensor?

This is more of a technical question than a bug report or a feature request at this stage.

Happy to perform additional tests on my three units if useful.

Thanks!

---

mathieuletyrant :

Hi! 352–357 have never been tested in write: they're the defaults the app's scheduling assistant pre-fills, not setpoints the unit regulates on, so they stay read-only.

For 100506, your rooms don't declare occupancy as available (217 has no bit 16, 100024 = 0) and the app shows no presence switch, so the write does nothing on a Takao without a sensor.
