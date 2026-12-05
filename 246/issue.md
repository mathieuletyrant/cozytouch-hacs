# Missing Eco mode on Atlantic Takao M2 Confort – capability 100507 suppressed (model 559)

minimicro34 :

### What the device is

* Brand: Atlantic
* Model: Takao M2 Confort
* Model ID: 559
* Gateway: CozyBox (500285)
* Communication interface: Naviclim (875311)

My installation consists of three Atlantic Takao M2 Confort indoor units of different capacities, connected to a multi-split outdoor unit. Each indoor unit has its own Naviclim interface.

All three units are successfully discovered and controlled through the Cozytouch integration.

### What is missing or wrong

<p style="margin: 0.0px 0.0px 12.0px 0.0px; font: 19.0px 'Times New Roman'; -webkit-text-stroke: #000000"><span style="font-family: 'Times New Roman'; font-weight: normal; font-style: normal; font-size: 19.00px; font-kerning: none">The Eco mode available in the official Cozytouch application is not exposed in Home Assistant, whereas Powerful mode is correctly exposed.</span></p>
<p style="margin: 0.0px 0.0px 12.0px 0.0px; font: 19.0px 'Times New Roman'; -webkit-text-stroke: #000000"><span style="font-family: 'Times New Roman'; font-weight: normal; font-style: normal; font-size: 19.00px; font-kerning: none">I performed a controlled test by enabling and disabling Eco mode from the official application, without changing any other settings, and downloaded diagnostics after synchronization.</span></p>
<p style="margin: 0.0px 0.0px 12.0px 0.0px; font: 19.0px 'Times New Roman'; -webkit-text-stroke: #000000"><span style="font-family: 'Times New Roman'; font-weight: normal; font-style: normal; font-size: 19.00px; font-kerning: none">Comparing the two diagnostic files confirmed the following values:</span></p>

Eco mode | Capability 100507
-- | --
Enabled | "1"
Disabled | "0"


<p style="margin: 0.0px 0.0px 12.0px 0.0px; font: 19.0px 'Times New Roman'; -webkit-text-stroke: #000000"><span style="font-family: 'Times New Roman'; font-weight: normal; font-style: normal; font-size: 19.00px; font-kerning: none">However, the diagnostics report:</span></p>
<p style="margin: 0.0px 0.0px 0.0px 0.0px; font: 20.0px Courier; -webkit-text-stroke: #000000"><span style="font-family: 'Courier'; font-weight: normal; font-style: normal; font-size: 20.00px; font-kerning: none">"ecoModeAvailable": "False"</span></p>
<p style="margin: 0.0px 0.0px 12.0px 0.0px; font: 19.0px 'Times New Roman'; -webkit-text-stroke: #000000"><span style="font-family: 'Times New Roman'; font-weight: normal; font-style: normal; font-size: 19.00px; font-kerning: none">Capability 100507 is also listed among the suppressed capabilities:</span></p>
<p style="margin: 0.0px 0.0px 0.0px 0.0px; font: 20.0px Courier; -webkit-text-stroke: #000000"><span style="font-family: 'Courier'; font-weight: normal; font-style: normal; font-size: 20.00px; font-kerning: none">"suppressed": [172, 100507]</span></p>
<p style="margin: 0.0px 0.0px 12.0px 0.0px; font: 19.0px 'Times New Roman'; -webkit-text-stroke: #000000"><span style="font-family: 'Times New Roman'; font-weight: normal; font-style: normal; font-size: 19.00px; font-kerning: none">This suppression is present on all three indoor units.</span></p>
<p style="margin: 0.0px 0.0px 12.0px 0.0px; font: 19.0px 'Times New Roman'; -webkit-text-stroke: #000000"><span style="font-family: 'Times New Roman'; font-weight: normal; font-style: normal; font-size: 19.00px; font-kerning: none">The official application allows Eco mode to be enabled and disabled despite the reported availability flag.</span></p>
<p style="margin: 0.0px 0.0px 12.0px 0.0px; font: 19.0px 'Times New Roman'; -webkit-text-stroke: #000000"><span style="font-family: 'Times New Roman'; font-weight: normal; font-style: normal; font-size: 19.00px; font-kerning: none">Expected behaviour: expose Eco mode as an independent Home Assistant switch, alongside the existing Powerful mode switch.</span></p>
<p style="margin: 0.0px 0.0px 12.0px 0.0px; font: 19.0px 'Times New Roman'; -webkit-text-stroke: #000000"><span style="font-family: 'Times New Roman'; font-weight: normal; font-style: normal; font-size: 19.00px; font-kerning: none">Could the availability flag or suppression logic be incorrectly preventing this capability from being exposed?</span></p>
<p style="margin: 0.0px 0.0px 12.0px 0.0px; font: 19.0px 'Times New Roman'; -webkit-text-stroke: #000000"><span style="font-family: 'Times New Roman'; font-weight: normal; font-style: normal; font-size: 19.00px; font-kerning: none">Reading the capability has been confirmed through diagnostics. Direct writes to capability 100507 from Home Assistant have not yet been tested.</span></p>
<p style="margin: 0.0px 0.0px 12.0px 0.0px; font: 19.0px 'Times New Roman'; -webkit-text-stroke: #000000"><span style="font-family: 'Times New Roman'; font-weight: normal; font-style: normal; font-size: 19.00px; font-kerning: none">I am available to test a fix or a beta release.</span></p>
<br class="Apple-interchange-newline">

### What the Cozytouch app offers for it

The official Cozytouch application exposes the following controls:

* Operating modes: Off, Automatic, Heating, Cooling, Dry and Fan only.
* Fan speeds: Low, Medium, High and Auto.
* Quiet mode (QUIET).
* Vertical airflow direction and oscillation.
* Temperature setpoint.
* Manual operation and native scheduling, depending on the operating mode.

The Options tab exposes two separate controls:

* Powerful
* Eco

Powerful is already available in Home Assistant.

Eco can be enabled and disabled directly from the official application, and its state is reflected by capability 100507 in the diagnostic data.

No corresponding Eco entity is currently available in Home Assistant.

### Screenshots of the Cozytouch app

<img width="1290" height="2796" alt="image" src="https://github.com/user-attachments/assets/a8e2c204-18c5-4c93-a1e5-4e2c0e8955b7" />

<img width="1290" height="2796" alt="image" src="https://github.com/user-attachments/assets/ff77714c-84e1-44ad-a5b0-3f04e3bc2d41" />

<img width="1290" height="2796" alt="image" src="https://github.com/user-attachments/assets/8a8188f8-03ec-4b8a-8cfb-38e205c66912" />


### Diagnostics

Two diagnostic files are attached to demonstrate the capability change:

* Eco ON: capability 100507 = "1"
* Eco OFF: capability 100507 = "0"

Both files were captured from the same installation, after synchronization, without changing any other settings."
       

[Diagnostic_eco_on.json](https://github.com/user-attachments/files/35883639/Diagnostic_eco_on.json)

[Diagnostic_eco_off.json](https://github.com/user-attachments/files/35883699/Diagnostic_eco_off.json)

### Versions

HA 2026.12.0, Cozytouch 2026.12.0, HAOS 18.5.rc1, Supervisor 2026.12.0

---

minimicro34 :

Small correction after reviewing both attached diagnostic files:

The filenames were accidentally swapped:

* Diagnostic_eco_on.json actually contains Eco OFF (100507 = 0).
* Diagnostic_eco_off.json actually contains Eco ON (100507 = 1).

I also confirmed that my three indoor units are exposed with different room model IDs:

* Living room: 557
* Staircase: 559
* Bedroom: 558

All three have ecoModeAvailable: False and capability 100507 in the suppressed capabilities list.

The controlled Eco ON/OFF test was performed on model 559. The original finding remains valid: capability 100507 reflects the Eco mode state in the official Cozytouch application.

Sorry for the confusion!

---

mathieuletyrant :

Hey,
Thanks for the report, I will check it tomorrow morning and keep you in touch :)

---

minimicro34 :

Thanks Mathieu! I’m available to test a fix or a beta release on my three indoor units if needed. :)

---

mathieuletyrant :

Hi, thanks for the report and the two diagnostic files, they helped a lot.

I checked how the Cozytouch app decides when to show the Eco option, and you were right, there was a bug on our side. The integration hid Eco on all AC rooms because another setup doesn't have it. The app actually decides room by room, and your Takao units do support it. It's fixed now.

I'm releasing a beta with the fix: 2026.12.1b246. In HACS, open the integration, click Redownload, enable "Show beta versions" and pick 2026.12.1b246, then restart Home Assistant.

Can you test it and let me know if it works? Basically:
- you should see an Eco mode switch next to Powerful mode on each room
- turn it on and off from Home Assistant and check if the Cozytouch app follows
- then download a new diagnostics file and attach it here

Thanks!

---

minimicro34 :

Hi Mathieu,

I’ve tested 2026.12.1b246 on my three Atlantic Takao M2 Confort indoor units (models 557, 558 and 559).

The Eco switches are now available on all three units and their states are correctly synchronized with the official CozyTouch app.

The new diagnostics confirm:

* ecoModeAvailable: true on all three models.
* Capability 100507 is mapped to eco_mode and is no longer suppressed.
* All five recorded Eco write operations completed successfully (landed: true, executionState: 3).
* No write refusals.
* No new CozyTouch errors or warnings related to Eco in the Home Assistant logs.

I’m attaching the updated diagnostic file for your review.

Thanks for the quick fix! :)

[config_entry-cozytouch-01M90DD4NV25SX7WEJ71P0Q78R.json](https://github.com/user-attachments/files/35906509/config_entry-cozytouch-01M90DD4NV25SX7WEJ71P0Q78R.json)

---

mathieuletyrant :

Fix will be available in the next release of 2026.12.x
Have a good weekend
