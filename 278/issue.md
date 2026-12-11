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

Et à côté du fichier, pour pouvoir lire ce programme correctement :

1. Une capture de l'écran de programmation du **lundi** dans l'app Cozytouch. Ta valeur `[[240,1],[480,2],[1080,1],[1320,3],…]` dit 04:00 → 1, 08:00 → 2, 18:00 → 1, 22:00 → 3 : il me manque ce que l'app appelle 1, 2 et 3 (présence, absence, nuit ?).
2. Les températures que l'app affiche pour chacun de ces trois états, que je comparerai à `absence_programming_state` (100196), `night_programming_state` (100197) et `presence_programming_state` (100198).

Sans ça je peux afficher des créneaux, mais pas dire quelle température ils demandent.


---

mathieuletyrant :

Je t'ai préparé une version bêta que tu peux installer `2000.1.1b278`.
Hésite pas à tester, et revenir vers moi. il me faudra après les tests le fichier de diagnostic qui contient les erreurs, capabilities, etc. nécessaires pour confirmer que tout marche. Sinon je peux pas release.
Merci
