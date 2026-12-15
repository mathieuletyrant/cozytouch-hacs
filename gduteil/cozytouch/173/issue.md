# Mapping modelId manquant/incorrect pour thermostats de circuit Navilink (1388, 1389) + options flow inaccessible

guns57 :

Tout d'abord merci pour cette intégration qui va me permettre de piloter ma PAC
Alfea Excellia S et ses circuits au quotidien.

J'ai noté quelques soucis dans le mapping des modèles qui je vous soumet.

[cozytouch.json](https://github.com/user-attachments/files/32430131/cozytouch.json)

Installation avec une PAC Alfea Excellia S et 2 circuits (radiateurs +
chauffage sol), chacun piloté par un thermostat Navilink (Navilink 228
pour les radiateurs, Navilink 105 pour le sol).

1) Mauvais mapping de modelId (model.py)
   - modelId 1388 → actuellement mappé "Doris étroit 1500W BLC" (TOWEL_RACK,
     model.py ligne ~285). Sur mon installation, ce modelId correspond en
     réalité au widget "de base" de mon thermostat Navilink 228 (circuit
     radiateurs) — le même appareil physique est aussi exposé via un widget
     "Air Conditioner" (modelId 557, zone "Chambres", lié par le tag
     iothubChildrenIds) qui donne les fonctions avancées (programmation,
     etc.). Donc 1388 n'est clairement pas un sèche-serviette ici.
   - modelId 1389 → aucune entrée dans model.py, tombe dans le générique
     "Unknown product (1389)". Correspond en réalité à mon second
     thermostat Navilink 105 (circuit chauffage sol, chauffage seul,
     pas de widget avancé associé pour celui-ci).
   - productId 55 et 56 respectivement (vs modelId 1388/1389).
   - Suggestion : les classer comme THERMOSTAT (comme le modelId 235,
     "Thermostat Navilink Connect"), avec un nom distinctif par modelId.

2) capabilityId 109 ("boiler_water_temperature") appliqué sans vérifier
   le type de device (capability.py ligne ~226). Sur les deux devices
   Navilink ci-dessus, la valeur remontée est cohérente avec une
   température ambiante (~20-23°C), pas une eau de chaudière. La capability
   116 (exhaust_temperature) fait déjà ce genre de vérification via
   modelInfos["exhaustTemperatureAvailable"] — un mécanisme similaire
   serait utile pour la 109 selon modelInfos["type"].

3) L'option "dump_json" / "create_unknown" (config_flow.py,
   OptionsFlowHandler) est inaccessible depuis l'UI : le menu "Configurer"
   n'apparaît jamais sur les entrées existantes. Il manque la méthode
   async_get_options_flow sur la classe ConfigFlow pour relier
   OptionsFlowHandler. À vérifier aussi : OptionsFlow écrit dans
   entry.options, alors que __init__.py lit entry.data["dump_json"] —
   même une fois le flow branché, la valeur ne serait probablement pas
   prise en compte sans ajuster ce point aussi.

Ci joint le json.

Merci 
Christophe


---

mathieuletyrant :

Salut @guns57 

J'ai repris cette intégration dans un fork qui vit sa propre vie : https://github.com/mathieuletyrant/cozytouch-hacs (à ajouter dans HACS en dépôt personnalisé). Je viens de publier la **2026.9.16** qui traite tes points. Elle date d'aujourd'hui, donc si HACS ne la voit pas encore, re-télécharge le dépôt et sélectionne la version à la main.

**Ce qu'elle donne sur tes cinq appareils :**

- 1388 / 1389 ne sont pas des sèche-serviettes, tu as raison. Le catalogue les appelle TESC_0 / TESC_1 : ce sont les slots de circuit de chauffage, ils arrivent maintenant en Heating circuit (<zone>). Le thermostat Navilink, lui, c'est le ROOM_0 (modelId 557) lié par iothubChildrenIds — il arrivait chez toi en « Air Conditioner », c'est corrigé aussi : Heating circuit (Chambres), avec les modes Off / Auto / Chauffage de l'app. La capability 166 lit 21 chez toi, ce qui est exactement cette liste.
- 1691 (ALFEA EXCELLIA S) et 1391 (GENERATOR_0) n'étaient pas mappés non plus, ils le sont depuis cette version.
- L'options flow est branché (async_get_options_flow), et les options sont relues correctement.

En revanche je n'ai pas touché à la capability 109. Ta lecture est plausible, mais ton dump est de septembre chauffage coupé : à ce moment-là l'eau d'un circuit et la pièce qu'il chauffe lisent la même chose, donc rien ne les sépare. Si tu peux m'en renvoyer un en plein hiver, une valeur à 45 °C sur un circuit trancherait, et je pose le garde-fou comme pour la 116.

Si tu as des soucis avec l'intégration, tu as un système pour télécharger un fichier de diagnostic et créer une issue sur mon repo, donc n'hésite pas.
