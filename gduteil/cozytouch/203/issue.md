# Naviclim – Room temperature values frozen since February 2026 (all 3 AC units)

mathieuhucbourg :

<html>
<body>
<!--StartFragment--><html><head></head><body><h2><span>Description</span></h2><p><span>I am using the custom Cozytouch integration (v2026.10.0) with an Atlantic Naviclim gateway controlling three Fujitsu/Sauter air conditioning units.</span></p><p><span>The room temperature values reported by the integration have been frozen since February 26, 2026.</span></p><h3><span>Current temperature values</span></h3>
Room | Reported temperature
-- | --
Living room | 22.75°C
Dining room | 22.00°C
Bedroom | 22.25°C

<p><span>The actual bedroom temperature is approximately 20°C according to an independent thermometer, while Home Assistant reports 22.2°C.</span></p><h3><span>Diagnostic findings</span></h3><p><span>The Cozytouch diagnostics show:</span></p><ul><li><p><span>Capability ID: </span><code><span>117</span></code></p></li><li><p><span>Capability name: </span><code><span>thermostat_temperature_z1</span></code></p></li><li><p><span>Last modification date: February 26, 2026, for all three rooms.</span></p></li><li><p><span>Other capabilities, including </span><code><span>target_temperature</span></code><span>, have much more recent modification dates.</span></p></li></ul><h3><span>What works</span></h3><ul><li><p><span>Changing temperature setpoints in the Cozytouch mobile application works.</span></p></li><li><p><span>Changes are reflected in Home Assistant.</span></p></li><li><p><span>Heating modes and schedules work.</span></p></li><li><p><span>The Naviclim gateway is online.</span></p></li></ul><h3><span>Troubleshooting already performed</span></h3><ul><li><p><span>Reloaded the Cozytouch integration.</span></p></li><li><p><span>Power-cycled the Naviclim gateway.</span></p></li><li><p><span>Checked the temperature history over 24 hours.</span></p></li></ul><p><span>None of these actions updated the room temperature values.</span></p><h3><span>Environment</span></h3><ul><li><p><span>Home Assistant OS 2026.10.4</span></p></li><li><p><span>Custom Cozytouch integration 2026.10.0</span></p></li><li><p><span>Atlantic Naviclim Hub</span></p></li><li><p><span>Three connected AC rooms</span></p></li></ul><h3><span>Expected behavior</span></h3><p><span>The </span><code><span>thermostat_temperature_z1</span></code><span> capability should report updated room temperatures.</span></p><h3><span>Question</span></h3><p><span>Is this a known issue with the Naviclim gateway or the integration? Is there a way to request a fresh temperature reading or diagnose why capability 117 is no longer updating?</span></p></body></html><!--EndFragment-->
</body>
</html>

[diagnostic_cozytouch_anonymise.json](https://github.com/user-attachments/files/34222374/diagnostic_cozytouch_anonymise.json)

---

mathieuletyrant :

Hey,
Use this https://github.com/mathieuletyrant/cozytouch-hacs, it should works, and if you have any issue, feel free to create an issue.
