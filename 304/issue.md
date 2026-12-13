# Divali Neo 1250W & 1000W - light / internal schedule

domopb :

Hello,

thanks for the last updates done :-)

Here are 2 extra questions :

- in the radiator menu, there is also the capability of presence detection (which switch on the light of the radiator) : is it published by the API? There should be something like a 3 states button : no detection (light always off) / detection (with light that is switch on when presence detected) / switch on the light (always) if it can be addressed via the API.

- concerning the modification of the internal schedule from ha : is it also possible via the API?

Thanks for your feedback about that.

---

mathieuletyrant :

Thanks! 

I checked the diagnostics from #291 (same radiators).

Presence detection light: as far as I can tell, the cloud doesn't expose it. The radiators send no setting for the light, so it looks like it's kept on the radiator itself. To be sure, change that setting, then attach a new diagnostics file taken right after: if the cloud records it, it will show there.

Schedule: yes. Version 2026.12.5, released yesterday, lets you edit the presence / absence / night programme from Home Assistant. Update, restart Home Assistant fully, then add the custom:cozytouch-schedule-card card to a dashboard. It hasn't been tested on a Divali Neo yet, so tell me whether the app follows when you change a day.
