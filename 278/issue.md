# Support du planning hebdomadaire du thermostat Atlantic PRE connecté (CozyBox)

Neno-13 :

Bonjour Mathieu,

Mon thermostat Atlantic PRE connecté fonctionne avec l'intégration Cozytouch 2026.12.4, mais la carte de programmation hebdomadaire ne fonctionne pas.

Configuration :

Home Assistant Core 2026.12.2

CozyBox : modelId 2449

ROOM_0 : modelId 557

THERMOSTAT PRE CONNECTÉ : modelId 1505

L'action cozytouch.get_schedule retourne l'erreur suivante :

reports no heating program: it starts none of the seven-day runs at 196 or 100320

Le diagnostic montre que le thermostat utilise les capacités suivantes :

100334 à 100339 et 100341 : OccupancyScheduleMonday à Sunday

100196 : AbsenceDayXtd

100197 : PresenceNightXtd

100198 : PresenceDayXtd

Exemple de programmation du lundi :

[[240,1],[480,2],[1080,1],[1320,3],[0,0],[0,0],[0,0],[0,0],[0,0],[0,0]]

Ces capacités sont déclarées accessibles en écriture par Atlantic.

Serait-il possible d'ajouter la prise en charge de ce format dans get_schedule, set_schedule et cozytouch-schedule-card ?

Merci pour ton travail.

---

mathieuletyrant :

Salut,
Tu pourrais me donner le fichier de diagnostic ? Tu as les infos sur le readme 

