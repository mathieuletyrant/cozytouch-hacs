# Device report: chauffage Sauter OROSI 2

toat :

### What the device is

Sauter OROSI 2
https://www.confort-sauter.com/radiateurs/radiateur-electrique-connecte/orosi-2

### What is missing or wrong

Il y a plein d'options qui sembles être plutot lié à une clim reversible. Comme "Mode Oscillation" ou le mode "Cool" dans l'entité climate.
C'est un chauffage simple avec les options :
- détection fenêtre ouverte
- Absence 
- Consomation

### What the Cozytouch app offers for it

- détection fenêtre ouverte
- Absence 
- Consomation
- Thermostat classique

### Screenshots of the Cozytouch app

<img width="1040" height="1960" alt="Image" src="https://github.com/user-attachments/assets/f60d4606-c44e-4ff0-bcbc-c7854890b49c" />

### Diagnostics

Je préfére pas afficher ces info publiquement. J'enverai en privé le fichier.

### Versions

HA 2026.10.1

---

jiuliano31 :

Bonjour, même problème avec les radiateurs TAluha de chez SAUTER. J'ai effectivement beaucoup trop de contrôles et capteurs qui ne correspondent pas à un radiateur mais à un climatiseur. Ca avait été corrigé un moment il y a quelques semaines il me semble mais je vois ce jour (il faut froid dans le Sud), c'est toujours le cas.
Merci pour ton aide !!
Julien

---

mathieuletyrant :

Bonjour,

Je ne peux rien faire sans le fichier de diagnostic, pouvez-vous me l'envoyer ?
J'essaye de développer une integration avec très peut de code (spécifique), donc il me faut toute les données du cloud pour mieux comprendre comment ça marche :) 

---

mathieuletyrant :

J'y pense, mais vous pouvez m'envoyer le fichier à cette adresse [midtown_saucers9e@icloud.com](mailto:midtown_saucers9e@icloud.com).

---

mathieuletyrant :

Merci pour le retour, et à Julien pour le Taluha.

Effectivement ça a marché un temps. Le correctif d'il y a quelques semaines reconnaissait les radiateurs derrière une CozyBox d'après une liste de modèles écrite en dur. Quand l'intégration a arrêté de coder les modèles en dur pour lire ce que les appareils déclarent eux-mêmes, ce cas particulier a disparu, et toutes les pièces derrière une passerelle sont redevenues des « clims ». D'où le mode Cool, l'oscillation, le mode silence et la consigne froid.

La correction utilise une capability que la pièce rapporte elle-même, `thermal_generator`, qui dit ce qui la chauffe : 128 (radiateur électrique) sur les Taluha, 8 (clim split) sur les vraies clims. Une pièce qui ne déclare que du chauffage électrique ne propose plus que Arrêt / Chauffage, sans ventilation, oscillation, silence ni consigne froid. Ça ne dépend plus ni du modèle ni de la passerelle, donc ça vaut aussi pour les sèche-serviettes et les planchers chauffants.

Ce sera dans la prochaine version. @toat, ton fichier de diagnostic reste utile : il confirmera que ton OROSI 2 déclare bien `thermal_generator`. Si la valeur est absente chez toi, ta pièce gardera le comportement actuel, et il faudra trouver autre chose.

---

jiuliano31 :

Salut, est-ce que c'est bon ?
J'ai supprimé et recréé les appareils et pour 2 radiateurs identiques
créés, je n'ai pas le même nombre d'entités créées : 89 pour l'un et 85
pour l'autre.

Je suis dispo si besoin. On peut se contacter en message/autre pour plus de
réactivité aujourd'hui si tu veux.

Bonne journée.
Julien

Le mar. 10 nov. 2026, 17:31, Mathieu Le Tyrant ***@***.***> a
écrit :

> Closed #190 <https://github.com/mathieuletyrant/cozytouch-hacs/issues/190>
> as completed via #203
> <https://github.com/mathieuletyrant/cozytouch-hacs/pull/203>.
>
> —
> Reply to this email directly, view it on GitHub
> <https://github.com/mathieuletyrant/cozytouch-hacs/issues/190?email_source=notifications&email_token=B4J4FCWZUQLVZXK5FHSVWCT5YM7GFA5CNFSNUABQM5UWIORPF5TWS5BNNB2WEL2JONZXKZKFOZSW45CON52GSZTJMNQXI2LPNYXTGNJXGAZTQMBRHE2DLJTSMVQXG33OU5RW63LNMVXHJJLFOZSW45FMMZXW65DFOJPWG3DJMNVQ#event-35703801945>,
> or unsubscribe
> <https://github.com/notifications/unsubscribe-auth/B4J4FCRVBA4YRJTK4P2SXDT5YM7GFAVCNFSNUABGKJSXA33TNF2G64TZHMYTGMZZGE4TSMRYGA5US43TOVSTWNJZGU3TONRSGU4TPILWAI>
> .
> Triage notifications, keep track of coding agent tasks and review pull
> requests on the go with GitHub Mobile for iOS
> <https://github.com/notifications/mobile/ios/B4J4FCQWG7SF5AH5MWG63DD5YM7GFA5CNFSNUABQM5UWIORPF5TWS5BNNB2WEL2JONZXKZKFOZSW45CON52GSZTJMNQXI2LPNYXTGNJXGAZTQMBRHE2DLJTSMVQXG33OU5RW63LNMVXHJJLFOZSW45FKMZXW65DFOJPWS33T>
> and Android
> <https://github.com/notifications/mobile/android/B4J4FCW2FMHOP3LLZ3HQOTD5YM7GFA5CNFSNUABQM5UWIORPF5TWS5BNNB2WEL2JONZXKZKFOZSW45CON52GSZTJMNQXI2LPNYXTGNJXGAZTQMBRHE2DLJTSMVQXG33OU5RW63LNMVXHJJLFOZSW45FOMZXW65DFOJPWC3TEOJXWSZA>.
> Download it today!
> You are receiving this because you commented.Message ID:
> ***@***.***
> com>
>


---

mathieuletyrant :

Tu peux me contacter par email ca sera plus simple (tu a l'e-mail sur le README)
