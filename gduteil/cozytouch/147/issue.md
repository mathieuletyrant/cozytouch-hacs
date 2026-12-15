# Support Atlantic Murao Premium with Hub 1457 - json

elz64 :

Bonjour

Je viens d'avoir un monosplit Atlantic Murao qui doit passer par votre integration Cozytouch (j'ai avec la clim le hub cozytouch qui est installé et fonctionnel, reconnu par votre integration mais pas du tout la clim: plein d'entités inconnues)
voici le json généré, vous pouvez faire quelque chose pour tout ca svp ?

Merci

[Cozytouch.json](https://github.com/user-attachments/files/29786689/Cozytouch.json)



---

mathieuletyrant :

Salut @elz64 

Ton Murao est déjà pris en charge. Dans ton JSON il apparaît sous ROOM_0 (modelId 557), et ce modèle est mappé.

Si tu ne le vois pas, c'est que l'intégration n'ajoute qu'un seul appareil par entrée. À l'ajout, la liste demande d'en choisir un, et tu as sans doute pris le HUB. Refais Ajouter une intégration → Cozytouch et sélectionne cette fois ROOM_0.

Le troisième appareil (THZONE_0, modelId 1505) n'est pas une machine manquante : il porte le même zoneId que ta clim. C'est sa zone thermique, pas un deuxième appareil.

Pour les entités inconnues, décoche Create entities for unknown capabilities — c'est cette option qui les crée toutes.

Je maintiens un fork de ce projet ici : https://github.com/mathieuletyrant/cozytouch-hacs. Si tu veux qu'on mappe le 1505, ouvre-y une issue avec des captures de l'appli Cozytouch pour cette clim : c'est ce qui permet de nommer les capacités.
