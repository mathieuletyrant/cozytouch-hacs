# Device report: Pompe à Chaleur (Atlantic alféa excellia AI 14)

MotorSportF1 :

### What the device is

Pompe à Chaleur (Atlantic alféa excellia AI 14)
R002411400
par Atlantic Group
Micrologiciel : C667210

### What is missing or wrong

Hello,

On Cozytooch, it's possible to change the profil like "Comfort, Eco" but on this application, I have only "Confort or Prog".

Thanks

### What the Cozytouch app offers for it

Here are the differences I can see between Overkiz and Cozytouch-hacs:

Overkiz:
Modes CVC      Auto, Chauffage, Éteint
Préréglages     Confort, Absent, Éco, Hors-gel, Externe, Maison

Cozytouch-hacs:
Modes CVC      Éteint, Chauffage
Préréglages     Prog, Confort

Result:
'Auto' is missing from the HVAC modes
‘Absent, Éco, Hors-gel, Externe, Maison’ are missing from Presets.
And I imagine the Prog is the same to Maison.

See the screen

<img width="1855" height="711" alt="Screenshot_2026-12-23_18-43-29" src="https://github.com/user-attachments/assets/15978414-4c03-44a2-a3ea-543b508665cd" />

Thanks

### Screenshots of the Cozytouch app

<img width="1894" height="709" alt="Screenshot_2026-12-23_18-06-47" src="https://github.com/user-attachments/assets/1978f009-5480-4c8a-8c55-1e395fce1841" />

### Diagnostics

[config_entry-cozytouch-01MAFSYSBTAPJX3SPPE5ZPGQ5D.json](https://github.com/user-attachments/files/36772502/config_entry-cozytouch-01MAFSYSBTAPJX3SPPE5ZPGQ5D.json)

### Versions

Home Assistant OS Core 2026.12.3 | Cozytouch Version 2026.12.9

---

mathieuletyrant :

Thanks for the report and the dump, that helped.

Next release adds an Eco preset on the zone, next to Prog and Comfort (#338). I can't test it on real hardware, so if you can try it and tell me whether the zone really switches to the eco setpoint, that would be great.

For the rest of the Overkiz list, it's already there but under other names:
- Auto / Home is our Prog preset, the zone follows its schedule
- Away is the absence on the heat pump device (a switch and two dates)
- Frost protection has no direct equivalent, the closest is turning the zone off
- External is for a wired thermostat, I left it out since nobody has one so far

I also added a radio signal sensor on the heat pump and the water heater, disabled by default.

One thing I'm not sure about: in the Cozytouch app itself, do you actually see a way to leave the zone in Eco permanently? From what I can tell the app only offers off, schedule and comfort. A screenshot of that screen would help.

---

MotorSportF1 :

In the Android app, it is not possible to disable Eco mode.
You can only disable the zone or switch off the heating – and therefore the heat pump.
You can simply adjust the pre-set temperature values for modes such as Eco, Comfort for heating, or Heating in away mode.
See screenshots.

<img width="1080" height="2400" alt="Screenshot_2026-12-23-22-13-23-485_fr thermor cozytouch" src="https://github.com/user-attachments/assets/b8fdf479-425a-47ba-9997-6d8292c08c82" />
<img width="1080" height="2400" alt="Screenshot_2026-12-23-22-13-50-667_fr thermor cozytouch" src="https://github.com/user-attachments/assets/fe836dee-3371-415e-bcc6-29d1cb000e10" />
<img width="1080" height="2400" alt="Screenshot_2026-12-23-22-14-16-496_fr thermor cozytouch" src="https://github.com/user-attachments/assets/36692043-585c-4730-81cf-0d46a372612d" />

---

mathieuletyrant :

Hey,
Fixed deployed in version 2026.12.10
Merry Christmas 🎄 
