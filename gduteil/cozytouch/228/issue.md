# Support for Atlantic Divali Neo 1250W and 1000W (via Cozytouch Atlantic)

domopb :

Hello,
First, thank you for your great work on this integration!
I have Atlantic DIVALI NEO electric radiators (DIVALI NEO H 1250W & 1000W BLC) connected through a Cozytouch bridge.
Currently, the integration successfully connects to my account and discovers the Cozytouch bridge (1 device, 11 entities), but the radiators themselves do not show up as climate entities (or devices).
Please find attached the anonymized JSON export generated from the integration (Cozytouch.txt - renamed from .json for GitHub upload) containing the gateway and radiator data (thzone_0, etc.).
Let me know if you need any additional details or testing!
Thanks!

[cozytouch.txt](https://github.com/user-attachments/files/36180601/cozytouch.txt)

---

mathieuletyrant :

Hello @domopb 
Can you try this integration https://github.com/mathieuletyrant/cozytouch-hacs ? And tell me if you can see your radiator as climate entities ? :) 
Have a nice day

---

domopb :

Hello,
thanks for your responsiveness!
With this integration, I see 3 devices : Hub / ROOM_0 / ROOM_1 (+ septup1).
My radiators are the devices named "ROOM_0" and "ROOM_1". Both have 81 entities.
Do you want other information about what I get?


---

mathieuletyrant :

It seems ok ?

---

domopb :

Yes, more or less : a lot functionnalities appear in "Diagnostics" and are unavailable (when activated).
In Controls there should not be comfort/eco/... setpoints ? Open window detection? Current heating mode ? etc.

What the best approach concerning the automation : not using the internal schedule of the radiator and send (through ha) orders to the radiators (eco / comfort / ...)? Or set (and update) the internal schedule of radiators through ha and let the internal schedule drive locally the radiator ?
Thanks

---

mathieuletyrant :

Thanks for testing 🙏

The Divali Neo isn't fully mapped yet, that's why most of its capabilities show up as diagnostic entities and some stay unavailable. Feel free to open an issue in https://github.com/mathieuletyrant/cozytouch-hacs and attach to it:
- the diagnostic file (Settings > Devices & services > Cozytouch > ⋮ > Download diagnostics)
- some screenshots of the official Cozytouch app for one radiator (main screen, modes, comfort/eco setpoints, open window detection, schedule and settings)

It will help me better understand your system and the potential issues, and add the missing controls in the same way as the app.

For the schedule, I'd keep the radiator's internal schedule and edit it from HA. It runs locally, so it keeps working if HA or the Cozytouch cloud is down, and you can use HA only for exceptions (away mode, presence…).

---

mathieuletyrant :

I created a beta version for you: 2000.1.1b284, if you can test it.
And if we can continue in dedicated issue in https://github.com/mathieuletyrant/cozytouch-hacs  🙏 
