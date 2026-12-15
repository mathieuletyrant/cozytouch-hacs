# Alfea Extensa S Duo: entities are readable, but writes do not reach the heat pump

koles142 :

Hi,

I am testing the integration with an Atlantic Alfea Extensa S Duo.

The integration can read the device correctly and Home Assistant receives updates from the heat pump. For example, when I change a value directly on the heat pump/controller, the corresponding value in Home Assistant updates correctly.

However, writes in the opposite direction do not work.

If I change the heating target temperature or DHW-related values in Home Assistant, the new value is shown temporarily in HA, but the change is not applied to the heat pump.

So the current behavior is:

Heat pump -> Cozytouch/Magellan -> Home Assistant: works
Home Assistant -> Cozytouch/Magellan -> Heat pump: does not work

Device information from the JSON dump:

Main heat pump:
- name: Alfea Extensa S
- longName: Alfea Extensa S Duo
- modelId: 2303
- productId: 54
- modelFamily: Heat_Pump

Heating room / zone:
- name: ROOM_0
- modelId: 557
- productId: 26

DHW:
- name: DHW_0 DEFAULT
- modelId: 1376
- productId: 47

There is also:
- TESC_0 DEFAULT
- modelId: 1388
- productId: 55

Examples from ROOM_0:

- capabilityId 40 = 21.0
  This appears to be the heating target temperature.

- capabilityId 117 = current room temperature
  This updates correctly from the heat pump/controller.

- capabilityId 177 = 25.0
  This appears to be the cooling target temperature.

ROOM_0 also exposes many schedule-related and additional capabilities.

For DHW, the integration also receives live data correctly, including the current tank temperature and several setpoint-related capabilities.

I enabled:
- Create entities for unknown capabilities
- Dump a JSON file with received data

The model therefore appears to be readable through the Magellan API, but write support/mapping for this Extensa S Duo variant may be missing or incomplete.

Could you please check whether Alfea Extensa S Duo modelId 2303 / ROOM_0 modelId 557 / DHW modelId 1376 needs a dedicated write mapping?

I can provide an anonymized JSON dump if needed.

I have removed the following private data from the dump before sharing:
- address
- city/locality
- postal code
- latitude/longitude
- gateway serial number
- device URL
- device IDs
- setup ID
- gateway ID

Thank you.

[Cozytouch_anonymized.json](https://github.com/user-attachments/files/33075372/Cozytouch_anonymized.json)

---

GolfPapaOscar79 :

Also have a recent Alfea Extensa S Duo with 2 navilink 225, there is absolutely no solution right now to handle that. 
Cozytouch sees it, but that's it. 
It's a shame that such modern devices are not possible to integrate in a domotic system.
I don't even see target temperatures, how do you see that ?

---

gduteil :

A big change in integration is coming, a pre-release is available.
You can download it from HACS/Cozytouch, select "Reinstall/Redownload" from menu on top-right and select version 2026.10.1b1.

Be careful, you will need to reconfigure the device after update and will probably loose entities history

---

GolfPapaOscar79 :

Does not work for me for now. Downloaded it, everything became unavailable, with "Integration errors" on the integration.
But it's a good thing that new stuff is coming ! Thanks

---

gduteil :

Did you try to remove your device after 2026.10.1b1 installation and reinstall it again ?

---

GolfPapaOscar79 :

Wow ! that's incredible !
I see everything now, climate entities are here, my 2 zones, I can manage target temperatures, I even see my heaters in bathrooms !
Huge thanks for this update ! 
If you need feedback/testing, don't hesitate to ask.


---

GolfPapaOscar79 :

Noticed something I can't control : switch a circuit from heating to cooling. I don't see the cooling choice in climate entities.

---

mathieuletyrant :

To avoid deleting devices with the new version we need first to release this PR https://github.com/gduteil/cozytouch/pull/180 @gduteil 

---

mathieuletyrant :

> Noticed something I can't control : switch a circuit from heating to cooling. I don't see the cooling choice in climate entities.

Can you send us the diagnostic files from the integration and a screenshot of the Atlantic app to see the difference ? 

---

GolfPapaOscar79 :

Diagnostic file joined, hope there is no personnal data in it, only did a brief check.
And screenshots of Cozytouch app for the navilink. I don't get the "cooling" choice in HA.
Hope it helps.

<img width="603" height="1311" alt="Image" src="https://github.com/user-attachments/assets/59fda0e6-7ba7-47b5-aa29-06b28a2302cf" />
<img width="603" height="1311" alt="Image" src="https://github.com/user-attachments/assets/54386fca-0faa-47a1-94ae-4d1b0c7b0952" />

[config_entry-cozytouch-01M4Z6PMS75VTKR80B9YS75489.json](https://github.com/user-attachments/files/33504922/config_entry-cozytouch-01M4Z6PMS75VTKR80B9YS75489.json)
