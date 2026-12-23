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
