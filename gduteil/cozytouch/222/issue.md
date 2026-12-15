# Device report: One value not mapped : 371

Schirrms :

### What you see, and what you expected

Cozytouch tells me that my ALFEA EXTENSA S reports a '371' abilities. The log file is attached, but there is the relevant part (I think) :
`      "371": {
        "name": "ROOM_SupportBoostDuration",
        "description": "Return 1 if the product supports setting a duration for the Boost",
        "type": "bool",
        "writable": false,
        "unit": "b",
        "min": 0.0,
        "max": 1.0,
        "resolution": 1.0
      },    
`

### Diagnostics file

[config_entry-cozytouch-01M5A4MPREM7Y758BQS1DM7SV2.json](https://github.com/user-attachments/files/35323101/config_entry-cozytouch-01M5A4MPREM7Y758BQS1DM7SV2.json)

### Screenshots of the Cozytouch app

Des capacités ne sont pas encore nommées
1 appareil(s) de ce compte remontent 1 identifiants de capacité que l'intégration ne nomme pas, ils n'arrivent donc pas du tout dans Home Assistant : 371.

C'est un manque dans le mappage, pas un défaut du matériel, et rien n'est cassé. Si vous souhaitez qu'ils soient lus, ouvrez un ticket en joignant votre fichier de diagnostic (page de l'appareil, trois points, Télécharger les diagnostics). Le fichier contient ce que chacun de vos appareils remonte, et ce que le catalogue de capacités d'Atlantic dit des identifiants qu'il connaît — soit l'essentiel du travail.

Cet avis disparaît de lui-même dès que le mappage rattrape son retard.

### Home Assistant version

2026.11.2

### Integration version

2026.10.0
