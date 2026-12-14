# [Bug] Recurring legacy domain and Marketplace errors after migration to Cozytouch Cloud

minimicro34 :

Hi Mathieu,

Following my successful migration to Cozytouch Cloud 2027.1.2b240 yesterday, I noticed two errors that initially appeared during the migration.

This morning, after updating Home Assistant Core from 2026.12.1 to 2026.12.2 and performing a normal restart, both errors appeared again.

The integration itself is still working correctly, with all four devices and existing entities preserved.

Environment

* Home Assistant Core: 2026.12.2
* Cozytouch Cloud: 2027.1.2b240
* Previous Cozytouch version: 2026.12.4
* Installation method: Marketplace (not HACS)
* Migration performed using the official repair procedure
* Atlantic CozyBox 500285
* Three Atlantic Takao M2 Confort units

Error 1 — Legacy services description

Logger: homeassistant.helpers.service

Source: helpers/service.py:545

December 11, 2026, 10:09:54 (Europe/Paris)

Failed to load services.yaml for integration: cozytouch

I checked the source code of 2027.1.2b240.

In custom_components/cozytouch_cloud/services.py, lines 466–479, services are intentionally registered under both the new domain and the legacy domain for backward compatibility.

However, services.yaml is now located under cozytouch_cloud.

Home Assistant Core’s service description loader appears to look for descriptions for every registered service domain.

Could the registration of these legacy service aliases explain this error?

Relevant source files:

* https://github.com/mathieuletyrant/cozytouch-hacs/blob/2027.1.2b240/custom_components/cozytouch_cloud/services.py#L466-L479
* https://github.com/home-assistant/core/blob/2026.12.2/homeassistant/helpers/service.py#L535-L550

Error 2 — Marketplace detects a reverse domain change

Logger: homeassistant.components.marketplace

Source: components/marketplace/utils/queue_manager.py:71

December 11, 2026, 10:10:29 (Europe/Paris)

<QueueManager> mathieuletyrant/cozytouch-hacs changed its domain from cozytouch_cloud to cozytouch, uninstall it and install it again

Despite this error, Marketplace reports:

* Domain: cozytouch_cloud
* Installed version: 2027.1.2b240
* Available version: 2027.1.2b240
* Installation directory: /config/custom_components/cozytouch_cloud
* Status: installed
* No pending update

I also compared the repository manifests:

* Default branch: cozytouch, version 2026.12.4
* Beta tag 2027.1.2b240: cozytouch_cloud

Could Marketplace be checking the default branch or stable release manifest independently of the installed beta, resulting in a false reverse domain migration detection?

This is only a hypothesis based on static code inspection.

Reproducibility

Both errors occurred:

* December 10, immediately after the domain migration.
* December 11, after a normal Home Assistant restart following the Core update.

Functional impact

No functional regression observed so far:

* All four devices remain connected.
* Existing entities are preserved.
* Dashboard controls remain operational.
* The integration is correctly identified as Cozytouch Cloud.

The three deprecation warnings previously reported in #270 are also still present in this beta, but are unrelated to this report.

I have deliberately avoided uninstalling the integration again or modifying the local configuration.

Do you think these two errors can be addressed within Cozytouch Cloud, or should the Marketplace issue be reported separately to Home Assistant Core?

Happy to perform additional tests if useful.

Thanks again! :)

---

mathieuletyrant :

Thanks for the careful report — both of your hypotheses were right.

**Error 1 (services.yaml):** ours. The old `cozytouch.*` service names are kept for existing scripts, and Home Assistant looks for their description in its own `cozytouch` integration, which has none. Fixed in #277, in the next beta. Harmless until then.

**Error 2 (Marketplace):** not ours. On refresh, the Marketplace compares the installed domain with the newest *stable* release, 2026.12.4, still under `cozytouch`. Harmless as well: updates are still offered, and it stops with the first stable release under `cozytouch_cloud`. Nothing to uninstall or change.

I'll leave this open until the beta is out so you can confirm.

---

minimicro34 :

Thanks for the quick fix and for confirming both hypotheses!

I’ll test the next beta and confirm the results after a normal Home Assistant restart.

I’ll leave the installation unchanged until then. Thanks again for your responsiveness! 🙏

---

minimicro34 :

Hi Mathieu,

I've updated to Cozytouch Cloud `2027.1.2b307` and restarted Home Assistant Core `2026.12.2`.

I can confirm that:

- The `Failed to load services.yaml for integration: cozytouch` error is gone.
- The three Overkiz deprecation warnings reported in #270 are also gone.
- All four devices and all 275 previously enabled entities are preserved.
- The integration is working normally.

The Marketplace domain mismatch error is still present, as expected, until the first stable release under `cozytouch_cloud`.

The fix from #277 is therefore validated on my installation.

Thanks again! 🙂
