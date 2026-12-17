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

---

minimicro34 :

Thanks for the clarification!

That perfectly explains the behaviour observed during my tests: the write succeeds and the HA preset changes to activity, but the unit’s behaviour remains unchanged.

Would it make sense to hide the presence switch and the activity preset on models that do not declare occupancy as available, based on capabilities 217 and 100024?

Regarding 352–357, I understand why they should remain read-only.

By the way, the migration to cozytouch_cloud with 2027.1.2b240 went smoothly on my installation. All four devices, existing entities and dashboard controls were preserved.

Thanks again!

---

mathieuletyrant :

Good idea :)

> By the way, the migration to cozytouch_cloud with 2027.1.2b240 went smoothly on my installation. All four devices, existing entities and dashboard controls were preserved.

Nice, thanks for the test 🙏 

---

mathieuletyrant :

https://github.com/mathieuletyrant/cozytouch-hacs/pull/275

I did what you suggested, and applied the same logic to two other buttons:

- Presence Mode and the activity preset are hidden on rooms without occupancy detection
- Boost Mode is hidden on air conditioners (it belongs to radiators; yours is Powerful Mode)
- Schedule Anticipation is hidden on rooms that do not declare it

After updating, the three old switches will show as unavailable: you can delete them by hand.

---

minimicro34 :

Hi Mathieu,

I've just updated to Cozytouch Cloud `2027.1.2b307`.

I noticed that the changes from #275 have not been carried over to the Cloud branch yet.

On my three Takao M2 units, the following switches are still available:

- Presence Mode
- Boost Mode
- Schedule Anticipation

The `activity` preset is also still available on all three climate entities.

I compared the source code of `2026.12.6` and `2027.1.2b307`. The following capability filtering flags are missing from the Cloud version:

- `presenceModeAvailable`
- `boostModeAvailable`
- `anticipationAvailable`

Could you also bring the #275 changes into the Cozytouch Cloud branch?

Apart from that, the new beta is working well on my installation.

Thanks again for your quick work! 🙂

---

minimicro34 :

Hi Mathieu,

A quick follow-up regarding version 2027.1.4b240.

Following the removal of Presence and Boost modes, the old entities remain in the Home Assistant entity registry, marked as no longer provided by the `cozytouch_cloud` integration.

Across my three air conditioning units, this leaves 12 orphaned entities:

- 3 Presence mode switches
- 3 Presence mode sensors
- 3 Boost mode switches
- 3 Boost mode sensors

The other sensors related to presence temperature settings and boost duration remain available.

Would it be possible to automatically remove these obsolete entities during the integration migration, so users don't have to clean them up manually?

Thanks again for your work! 🙂

---

mathieuletyrant :

Hey,

It's not possible to automatically delete unused entities. It must be deleted by hand.

Sorry 😞 

---

minimicro34 :

No worries, thanks for clarifying! 🙂

I've now manually removed all 12 orphaned entities from the entity registry.

All 21 remaining Presence and Boost parameter sensors are still available, and no Home Assistant restart was needed.

Everything looks good now. Thanks again for your work!
