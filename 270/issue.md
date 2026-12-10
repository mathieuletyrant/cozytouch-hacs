# Maintenance: Home Assistant 2026.12 deprecation warnings in OverkizZoneClimate (2026.12.4)

minimicro34 :

<p><span>Hi Mathieu,</span></p><p><span>After updating Cozytouch to 2026.12.4 and restarting Home Assistant, I noticed three new deprecation warnings related to the newly introduced Overkiz climate module.</span></p><p><span>This is a follow-up to #248, which was successfully resolved in #249. These warnings concern a different class, so I am opening a separate issue.</span></p><h2><span>Environment</span></h2><ul><li><p><span>Home Assistant Core: 2026.12.1</span></p></li><li><p><span>Cozytouch: 2026.12.4</span></p></li><li><p><span>Home Assistant OS: 18.5.rc1</span></p></li><li><p><span>Supervisor: 2026.12.1</span></p></li><li><p><span>Installation: Home Assistant OS (aarch64, KVM)</span></p></li><li><p><span>Atlantic CozyBox: 500285</span></p></li><li><p><span>3 × Atlantic Takao M2 Confort with Naviclim 875311</span></p></li></ul><h2><span>Deprecation warnings</span></h2><p><span>Logger: </span><code><span>custom_components.cozytouch.overkiz.climate</span></code></p><p><span>Source: </span><code><span>helpers/deprecation.py:714</span></code></p><p><span>First occurrence: December 10, 2026, at 19:35:39 (Europe/Paris).</span></p><p><span>All three warnings concern the </span><code><span>OverkizZoneClimate</span></code><span> class.</span></p>
Deprecated property | Recommended replacement | Removal version
-- | -- | --
_attr_temperature_unit | _attr_native_temperature_unit | HA 2027.11
current_temperature | native_current_temperature | HA 2027.11
target_temperature | native_target_temperature | HA 2027.11

<h2><span>Log messages</span></h2><pre><code><span>custom_components.cozytouch.overkiz.climate::OverkizZoneClimate provides the deprecated _attr_temperature_unit, this will stop working in Home Assistant 2027.11, use _attr_native_temperature_unit instead, please report it to the custom integration author

custom_components.cozytouch.overkiz.climate::OverkizZoneClimate provides the deprecated current_temperature, this will stop working in Home Assistant 2027.11, use native_current_temperature instead, please report it to the custom integration author

custom_components.cozytouch.overkiz.climate::OverkizZoneClimate provides the deprecated target_temperature, this will stop working in Home Assistant 2027.11, use native_target_temperature instead, please report it to the custom integration author</span></code></pre><h2><span>Additional observations</span></h2><ul><li><p><span>Before updating to 2026.12.4, the Home Assistant system log contained no errors or warnings after a clean restart.</span></p></li><li><p><span>All three warnings appeared immediately after restarting with 2026.12.4.</span></p></li><li><p><span>The Cozytouch integration is loaded successfully.</span></p></li><li><p><span>No functional regression has been identified so far.</span></p></li><li><p><span>My installation uses the CozyBox with Naviclim modules, so these warnings can occur even on an installation without the newly supported Overkiz heat pumps or boilers.</span></p></li></ul><h2><span>Expected behaviour</span></h2><p><span>Avoid these deprecation warnings while maintaining compatibility with older supported Home Assistant versions.</span></p><p><span>As with #248, there is no urgency given the removal date. This is simply a heads-up for future compatibility, particularly with the upcoming Cozytouch Cloud migration.</span></p><p><span>Happy to test a future fix on my installation.</span></p><p><span>Thanks again for your work! :)</span></p>

---

mathieuletyrant :

Rahhhh
On it 

---

mathieuletyrant :

Fix in the next release, I did the same fix as #248.

---

minimicro34 :

Thanks for the quick fix!

I also took the opportunity to test the migration from 2026.12.4 to 2027.1.2b240 using Home Assistant Marketplace.

Everything went smoothly:

* Enabling pre-releases immediately triggered the migration repair.
* Both migration steps worked as documented.
* All four devices retained their original device IDs.
* All 213 enabled entities are present, including my customized entity IDs, diagnostic sensors and Eco switches.
* My existing climate dashboard remains functional without any changes.
* No new errors after restarting Home Assistant.

The three Overkiz deprecation warnings reported in this issue are still present in 2027.1.2b240, as expected.

I’ll now wait for the next stable release.

Great work on the migration process, and thanks again for your responsiveness!
