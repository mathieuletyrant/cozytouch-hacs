# Device report: Cozytouch Alfea Extensa S

davidthierry100 :

### What you see, and what you expected

Titre : Support Alfea Extensa S (modelId 2298) : zone ROOM_0 non remontée, entité climate incorrecte

Bonjour,

Merci pour l'intégration. Avec une Atlantic Alfea Extensa S, la version 1.4 de l'intégration (HA 2026.10.4, Cozytouch) ne remonte presque rien d'utile. J'ai coché « créer des entités pour les capacités inconnues » et « générer le JSON » ; le fichier anonymisé est joint.

Structure remontée par le cloud (4 appareils) :
- modelId 2298 (Alfea Extensa S, Heat_Pump, 52 capacités) : unité principale
- modelId 557 (ROOM_0, 77 capacités) : zone
- modelId 1388 (TESC_0, 3 capacités)
- modelId 2326 (Alfea Extensa S, 12 capacités) : pression d'eau
ROOM_0, TESC_0 et 2326 ont isAvailable = false, alors que leurs valeurs sont à jour.

Problèmes constatés dans HA :
1. L'entité climate affiche 0 °C de température actuelle, aucune consigne, min/max à 0, et seulement les modes off/heat (pas de froid ni d'auto). Les préréglages basic/prog/override existent.
2. Rien n'est créé pour ROOM_0, qui contient pourtant la consigne et la programmation.
3. Le capteur « Température Chaudière » (capacité 109 = 20,97) ne correspond pas à la température de la pièce.

Correspondances que j'ai pu vérifier avec l'application Cozytouch :
- Consigne : 20,5 °C = capacités 17 et 40 de ROOM_0
- Température de la pièce : 20,8 °C = capacité 117 de ROOM_0 (20,82)
- Température extérieure : capacité 119 de l'unité (8,98), déjà correcte
- Programmation (confirmée OK dans l'app) : capacités 100320 à 100326 (chauffage) et 100327 à 100333 (froid probable), au format [minutes depuis minuit, température, indicateur]
- Température de l'eau affichée sur l'unité : 23 °C ; hypothèse : capacité 19 de TESC_0 (23,67), à confirmer

Pourriez-vous ajouter la prise en charge de ce modèle (climate avec modes chauffage/froid/auto/arrêt et préréglages, consigne, température de la pièce, programmation) ? Je peux tester et fournir d'autres relevés.

Merci d'avance

[Cozytouch_Alfea_Extensa_S_anonymise.json](https://github.com/user-attachments/files/34475449/Cozytouch_Alfea_Extensa_S_anonymise.json)

 !

[Cozytouch_Alfea_Extensa_S_anonymise.json](https://github.com/user-attachments/files/34475381/Cozytouch_Alfea_Extensa_S_anonymise.json)

### Diagnostics file

 
[Cozytouch_Alfea_Extensa_S_anonymise.json](https://github.com/user-attachments/files/34475605/Cozytouch_Alfea_Extensa_S_anonymise.json)

### Screenshots of the Cozytouch app

 
<img width="1080" height="2340" alt="Image" src="https://github.com/user-attachments/assets/8a542b81-f41b-44a7-9fb4-df21a69db0b0" />

### Home Assistant version

2026.11.0

### Integration version

2026.10.5

---

davidthierry100 :

Merci pour votre solution

---

GolfPapaOscar79 :

Maybe it should help : https://github.com/gduteil/cozytouch/issues/177
The beta version works for me on Alfea Extensa S Duo, not fully, but it's a good start.
