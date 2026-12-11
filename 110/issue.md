# Ajoute alfea excellia s impossible

guns57 :

Salut,

j'ai cette erreur quand j'essaye d'ajouter mon compte cozytouch. Fonctionne avec l'integration de gduteil.

<img width="583" height="480" alt="Image" src="https://github.com/user-attachments/assets/18df358e-e05b-43b0-8e0f-526e7c75c6e9" />

J'ai même supprimé l'intégration gduteil pour être sûr.

Merci
Christophe.

---

mathieuletyrant :

Salut @guns57 

Etrange car ton screenshot c'est pas mon intégration 🤔 
Overkiz c'est l'intégration officiel de HA.

---

mathieuletyrant :

Tu as essayé de restart HA ? @guns57 

---

guns57 :

Salut, 
j'ai recommencé en supprimant tout et maintenant j'ai 3 appareils GENERATOR_0 DEFAULT, ALFEA EXCELLIA S et ROOM_0. ROOM_0 c'est le navilink 228 mais je ne vois pas le navilink 105 qui lui est câblé directement sur la PAC.

Mon compte Atlantic a deux circuits de chauffage indépendants gérés par un seul générateur/PAC :

Circuit "Chambres" — possède un widget pièce associé (ROOM_0, modelId 557), correctement détecté comme appareil de type thermostat (titre "Thermostat Chambres" une fois ajouté). Fonctionne très bien.
Circuit "Pièces de vie" (physiquement un Navilink 105, plancher chauffant) — n'a aucun widget pièce associé sur le compte.
Après la configuration de l'intégration (v2026.9.16), seulement 3 subentries sont créées : la PAC, le générateur, et ROOM_0. Le circuit "Pièces de vie" n'apparaît nulle part — ni dans l'étape "ajouter un appareil", ni même dans le diagnostic téléchargé.

Cause racine (à la lecture du code)
model.py classe correctement les modelId 1388–1390 (TESC_SLOTS) en tant que CozytouchDeviceType.ZONE.
account.device_summaries() exclut explicitement les appareils ZONE de la liste proposée dans le flux de configuration ("Zones are left out").
hub.get_diagnostics() exclut aussi les ZONE, pour la même raison.
Cette conception suppose implicitement que chaque circuit ZONE est aussi représenté par un appareil séparé et ajoutable (comme le "widget pièce" dans la plage 557–561) qui porte ses véritables entités. C'est le cas pour mon circuit "Chambres", mais pas pour "Pièces de vie" — ce circuit n'a aucun widget pièce sur mon compte, seulement l'appareil brut de type ZONE. Comme les ZONE sont filtrées partout, il n'existe actuellement aucun moyen — ni via l'UI, ni via le diagnostic — d'y accéder.

Preuve
Le dump de diagnostic (config_entry diagnostics) de mon entrée liste ces zones :
"zones": [
  { "id": 1048126, "name": "zoneTechnique", "zoneType": 2, "numberOfDevices": 2 },
  { "id": 1048127, "name": "Chambres", "zoneType": 29, "numberOfDevices": 1 },
  { "id": 1048128, "name": "Pièces de vie", "zoneType": 29, "numberOfDevices": 1 },
  { "id": 1048129, "name": "Chambres", "zoneType": 1, "numberOfDevices": 1 }
]
"Pièces de vie" (zone 1048128) indique 1 appareil, mais cet appareil n'apparaît jamais dans data.devices du même diagnostic, ni dans le sélecteur "ajouter un appareil" — il est filtré en tant que ZONE avant que l'une ou l'autre liste soit construite.

Environnement
Home Assistant Core 2026.9.3
Atlantic Cozytouch (mathieuletyrant/cozytouch-hacs) 2026.9.16
Installé via HACS

Correctif suggéré
Quand un appareil de type ZONE n'a aucun appareil non-ZONE frère partageant son zoneId, prévoir un repli qui l'expose quand même (soit ajoutable dans le sélecteur, soit avec des entités climat/capteurs génériques sous son générateur parent) plutôt que de le faire disparaître silencieusement. Au minimum, il devrait apparaître dans le dump de diagnostic pour que les utilisateurs concernés puissent au moins voir qu'il est bien connu du compte.

[diag.json](https://github.com/user-attachments/files/32454478/diag.json)

Merci
Christophe

---

mathieuletyrant :

Salut @guns57 

J'ai release la version `2026.9.18`, cette version améliore le dump file pour me retourner toutes les entities, ça va m'aider pour ton cas :) (Si tu peux me donner le nouveau dump).

De plus sur la version `2026.9.17` j'ai un gros refacto où je reproduit la logic de l'app ios/android, et donc plus de mapping par modelId etc.

---

guns57 :

maj faite voici le json.
Pas de nouveaux appareils detectés.

[config_entry-cozytouch-01M31AKG9NB6A24HJJ5GBFKYRG (1).json](https://github.com/user-attachments/files/32455082/config_entry-cozytouch-01M31AKG9NB6A24HJJ5GBFKYRG.1.json)

---

mathieuletyrant :

J'ai release une nouvelle version @guns57 
Hésite pas à me donner ton dump et des photos de ton app mobile ios/android de Cozytouch pour mieux comprendre ton flow.

En gros j'ignorais les zones, car chez moi ça ne sert à rien, mais dans ton cas ça sert, et pour déterminer si c'est utile ou pas, j'utilise une capability

---

guns57 :

Un nouvel appareil TESC_1 DEFAULT est apparu. Par contre il lui manque pas mal d'entités, rien sur le programmation par exemple.
Concernant l'app, le navilink 105 n'apparait pas du tout. Je pense parce qu'il est câblé et pas connecté en zigbee.

[config_entry-cozytouch-01M31AKG9NB6A24HJJ5GBFKYRG (2).json](https://github.com/user-attachments/files/32456310/config_entry-cozytouch-01M31AKG9NB6A24HJJ5GBFKYRG.2.json)

---

mathieuletyrant :

Salut @guns57

J'ai regardé ton dump : ton circuit "Pièces de vie" remonte que 4 valeurs (consigne 20°C, température d'eau, et 2 trucs de diag). ROOM_0 en remonte 70, dont toute la prog hebdo. Donc c'est pas moi qui zappe des entités, Atlantic envoie rien de plus pour ce circuit là. Ça colle avec le fait que le Navilink 105 apparaisse pas dans l'app non plus.

Je peux quand même essayer de rendre la consigne modifiable depuis HA, mais avant : tu peux la changer où, cette consigne ? Si c'est nulle part à part sur la PAC directement, l'écriture va partir dans le vide et j'aurai ajouté un bouton qui sert à rien. Et il me faudrait les min/max acceptés (10-35 comme l'autre circuit ?).

---

guns57 :

La consigne se change soit sur le navilink en ce qui conserve la temperature de l'air, soit sur la PAC pour la température de départ.
Les valeurs min et max sont des paramètres du navilink.

Dommage qu'Atlantic ne remonte pas plus d'infos :-(

Merci en tout cas pour ton travail et ta réactivité 

---

mathieuletyrant :

Ouais désolé je pense pas qu'on peut faire mieux pour ton cas :) 
Je peux pas faire mieux que l'app IOS/Android
