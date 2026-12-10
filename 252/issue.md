# Device report: Naema 2 Duo 35

astrmn :

### What the device is

Hi,

I found your integration because I was having some issues with the native Overkiz Cozytouch integration in Home Assistant.

### What is missing or wrong

Climate card not working.
Most controls are wrong.

### What the Cozytouch app offers for it

Preset modes: Off, Manual, Scheduled
Boost for warm water

### Screenshots of the Cozytouch app

<img width="603" height="1311" alt="IMG_6959" src="https://github.com/user-attachments/assets/6b197cb3-8863-4b22-b69b-888a35980293" />
<img width="603" height="1311" alt="IMG_6960" src="https://github.com/user-attachments/assets/fc21936e-d599-4981-a1aa-79b07ef526cf" />
<img width="603" height="1311" alt="IMG_6961" src="https://github.com/user-attachments/assets/a22c3b81-d210-43c9-a1c9-ca46b5f77ec2" />
<img width="603" height="1311" alt="IMG_6962" src="https://github.com/user-attachments/assets/2f96bd5e-4c47-4265-b1aa-bc19c1db78d6" />
<img width="603" height="1311" alt="IMG_6963" src="https://github.com/user-attachments/assets/51faac6f-78ca-4a4a-8256-e2e69d884dc1" />
<img width="603" height="1311" alt="IMG_6964" src="https://github.com/user-attachments/assets/81a1bcf3-3599-46e4-b68a-138ed1164439" />
<img width="603" height="1311" alt="IMG_6965" src="https://github.com/user-attachments/assets/86a6efb0-b031-44c1-9ed7-841700888453" />
<img width="603" height="1311" alt="IMG_6966" src="https://github.com/user-attachments/assets/8b29283a-b31f-4366-9766-d4221df77e01" />

### Diagnostics

[config_entry-cozytouch-01M968HZDWQ007AZN2YDWBXP6T.json](https://github.com/user-attachments/files/35944737/config_entry-cozytouch-01M968HZDWQ007AZN2YDWBXP6T.json)

### Versions

HA: 2026.12.0 Integration: 2026.12.3

---

mathieuletyrant :

Thanks! 

The broken climate card was our bug (null values crashed the entity), fixed in #253.

But your boiler seems to use Atlantic's other protocol, the one the official Overkiz integration uses, so controls may not work here. Can you try the DHW boost from HA and send a new diagnostics file? If the write is refused, the Overkiz integration is the way to go.

Out of curiosity, what wasn't working with Overkiz?

---

astrmn :

Hello, 

basically I am missing some information like the pressure and modifying some basic values like "température absence", "temperature confort", ... and this is working with your integration. Values are changing in the app if I change values via the controls in the integration. 
Also what Overkiz does not cover, is when someone is changing the value on the thermostat (override temperature). This value will not be shown and the "temperature consigne confort/eco" will be shown.... >> Just checked and it seems that this value is not being reported in your integration too.
Warm water on/off is also not reported (no value changing in the json file.

Boost via HA is not working. But when I change it within the App, I get capability 165 going from "false" to "true"
When trying to change Consigne DHW I get following error message.
<img width="668" height="82" alt="Capture d’écran 2026-12-07 à 21 26 48" src="https://github.com/user-attachments/assets/3d8e88db-f7e5-4dcc-83db-68bacc61cb2f" />

So far what I identified:

1 = Gaz Boiler (Chaudière) on 1 / off 0 / manual heating mode and warm water off 7 (????)
3 =
6 =
7 =
15 =
17 = Temperature Target (Consigne Confort Switch?)
19 =
20 = 
22 = warm water temperature (Consigne DHW Switch?)
23 = warm water temperature ()
39 = 
41 = Eco Temperature
44 = IO (8107644#6) Fossil energy consumption ch
45 = IO (8107644#5) Fossil energy consumption dhw
46 = IO (8107644#4) Fossil energy consumption total
73 = 
86 =
87 =
88 = 00000082 (AtlanticPassAPCBoiler) by Atlantic Group (Device name out of standard cozytouch integration (first line after « Device Info »))
89 =
90 =
92 =
93 =
100 = 
101 = 
103 = Planing Zone 1
106 =
107 =
108 =
109 =
110 = Current warm water temperature?!
111 =
116 =
117 = Measured temperature
120 =
148 = away until
149 = away from
151 = Zone Name ( Out of UI HA)
152 = Away mode (0 off / 2 on)
154 = Zone Name ( Out of JSON file)
159 = Durée dérogation
165 = Boost DHW
169 = Radio Signal
170 =
172 = Away temperature prog
184 =
185 =
188 =
218 =
58773 = Temperature target prog
107106 = 


---

mathieuletyrant :

@astrmn Tu peux essayer la version 2026.12.4 ?

L'intégration gère maintenant les appareils Overkiz : ton appareil sera supprimé et recréé côté Overkiz, avec de nouvelles entités. Fais une sauvegarde avant.

Si tu vois bien les appareils, essaie une commande (le boost eau chaude par exemple) et envoie-moi le diagnostic.

---

astrmn :

Salut!

Merci pour ta V12.4!

Ça fonctionne. J'ai pu activer l'eau chaude ainsi que le boost via l'intégration.

J'ai maintenant 4 appareils différents dans l'intégration:

- BL_actuator
- Maison
- Eau Chaude
- Salle de Bain (Sèche serviette)

[config_entry-cozytouch-01M993XGR0RBD4183WGM7TEB66-10.json](https://github.com/user-attachments/files/36180810/config_entry-cozytouch-01M993XGR0RBD4183WGM7TEB66-10.json)

Ce que j'ai constaté par contre: Si j'éteint le chauffage via la carte climate, je ne peux plus l'allumer.

<img width="611" height="735" alt="Capture d’écran 2026-12-10 à 20 12 56" src="https://github.com/user-attachments/assets/e5daf6a4-b609-4918-b08e-0e87b696b5c3" />
<img width="602" height="633" alt="Capture d’écran 2026-12-10 à 20 13 04" src="https://github.com/user-attachments/assets/094107ae-83b8-4ce5-b125-a7e128928943" />

Seconde chose: J'ai passé la consigne température confort à 20°C (12°C auparavant) et après passé le preset en mode programmation. Dans l'application, la consigne est bien prise en compte dans les paramètres, le thermostat est bien en mode programmation, mais la consigne actuelle ne s'actualise pas (ni dans l'application, ni dans la carte climate) (c'est peut-être un délai) **EDIT: Au second essai aucun soucis! C'était probablement effectivement un problème de délai**

<img width="583" height="606" alt="Capture d’écran 2026-12-10 à 20 11 18" src="https://github.com/user-attachments/assets/1a808efa-8dc7-49c9-aaef-88a608b705fe" />
<img width="404" height="385" alt="Capture d’écran 2026-12-10 à 20 11 25" src="https://github.com/user-attachments/assets/8900691b-1ac9-4d79-a9d5-c56008462cd2" />
<img width="603" height="1311" alt="IMG_7054" src="https://github.com/user-attachments/assets/130fa290-b073-45fd-b2e7-817c815ce267" />

---

mathieuletyrant :

@astrmn Merci pour le test, content que l'eau chaude et le boost passent !

Ton diagnostic a été pris avant tes essais sur le chauffage, donc je ne vois ni l'arrêt ni le changement de consigne dedans. J'ai besoin de deux diagnostics de plus pour décider quoi corriger.

**1. Chauffage éteint qui ne se rallume plus**

Pour le rallumer aujourd'hui : dans l'appareil de la chaudière (pas « Maison »), il y a un sélecteur de mode, remets-le sur chauffage.

Ensuite, peux-tu refaire l'essai :

1. Chauffage allumé, éteins-le depuis la carte climate.
2. Attends 2 minutes, puis télécharge le diagnostic **sans rien toucher d'autre**.
3. Regarde dans l'application Cozytouch ce qu'elle affiche à ce moment-là : la zone seule est éteinte, ou toute la chaudière est à l'arrêt ? Une capture de l

---

astrmn :

L'extinction du chauffage via la carte climate a pour conséquence également le passage du mode de fonctionnement dans "BL_actuator" (la chaudière) de "Chauffage" à "Arrêt" 

 <img width="784" height="638" alt="Capture d’écran 2026-12-10 à 20 32 30" src="https://github.com/user-attachments/assets/e3c6c3ad-aea2-40a2-ac95-02f04e31042a" />

Si je repasse la chaudière de "Arrêt" à "Chauffage", je peux à nouveau passer la carte climate en "Chauffage"

<img width="609" height="693" alt="Capture d’écran 2026-12-10 à 20 33 09" src="https://github.com/user-attachments/assets/08816a88-e536-45ca-a4ad-c039552a4385" />


Tout fonctionne donc parfaitement et ta carte climate affiche maintenant aussi la température de dérogation contrairement à l'intégration native de Overkiz.
Merci beaucoup pour tes efforts et ta rapidité! 
