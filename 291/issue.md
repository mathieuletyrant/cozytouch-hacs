# Divali Neo 1250W & 1000W

domopb :

Hi again,
I tried your 2000.1.1b284 release.
I attached the diagnostics json file (.txt) as well as some screenshots (.pdf).

[config_entry-cozytouch.txt](https://github.com/user-attachments/files/36237871/config_entry-cozytouch.txt)

[scsh.pdf](https://github.com/user-attachments/files/36237879/scsh.pdf)

If you want more information, you are welcome...

---

mathieuletyrant :

Thanks for the dump and the screenshots, they are exactly what was needed.

One thing first: your Home Assistant is still running the previous version. The dump shows 2000.1.1b284 installed on disk, but 2026.12.4 loaded in memory, so you have not seen the new build yet. A full restart of Home Assistant (not a reload of the integration) will load it.

After the restart, each room should show:
- four switches, as in your app's Options tab: open window detection, unexpected events, schedule anticipation, adaptive planning
- three temperature settings: presence, absence, night

The "presence mode" switch disappears, since your app does not have it.

Could you restart, check that these match your app, and attach a new diagnostics file? If you try changing one of the three temperatures from Home Assistant, tell me whether the app follows: that part has never been tested on a real device.

---

domopb :

Here are the new diagnostic file + a pdf with screenshots (in ha).
I tried to set the temperatures : it works 👍 

[config_entry-cozytouch.txt](https://github.com/user-attachments/files/36246527/config_entry-cozytouch.txt)
[scsh.pdf](https://github.com/user-attachments/files/36246528/scsh.pdf)



---

mathieuletyrant :

OK perfect, I will merge and deploy it in the next release. If you can, feel free to create another issue with what's wrong and a diagnostic file, again, and images.

---

domopb :

In the radiator menu, there is also the capability of presence detection (which switch on the light of the radiator) : is it published by the API? There should be something like a 3 states button : no detection (light always off) / detection (with light that is switch on when presence detected) / switch on the light (always) if it can be addressed via the API.
And concerning the modification of the internal schedule from ha : is it also possible via the API?

