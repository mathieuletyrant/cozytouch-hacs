# Mappage radiateur SAUTER Taluha

jiuliano31 :

Bonjour,
Les radiateurs sont reconnus mais comme des climatiseurs.
Peux-tu corriger cela stp ?
Je n'ai pas pu tester si les commandes fonctionnent en revanche.
Radiateur :
[](https://www.confort-sauter.com/radiateurs/radiateur-electrique-connecte/tahual))https://www.confort-sauter.com/radiateurs/radiateur-electrique-connecte/tahual)

Copie d'écran sur HA :
<img width="1080" height="2400" alt="Image" src="https://github.com/user-attachments/assets/b136935a-8255-4ff0-83bc-dde62b09d03b" />

Merci de ce que tu pourras faire.
Julien

---

mathieuletyrant :

Bonjour Julien,

Il nous faut le fichier de dump pour avoir les informations nécessaires pour ajouter ton modèle.

Tu peux installer mon intégration si tu veux : https://github.com/mathieuletyrant/cozytouch-hacs

---

jiuliano31 :

[latest.txt](https://github.com/user-attachments/files/32131928/latest.txt)
Est-ce que ça vous va ça ? (Je découvre le monde de github et  des intégrations non officielles...)

---

mathieuletyrant :

Ce n'est pas ça malheureusement,
Tu peux installer mon intégration, et quand toujours l'aura fais, tu auras un bouton pour télécharger un fichier de diagnostic.
C'est ce fichier qu'il me faut.

https://github.com/mathieuletyrant/cozytouch-hacs

---

jiuliano31 :

Là, je pense que c'est mieux...
Et merci +++

[config_entry-cozytouch-01M2A7WQGP3CFY9W8K2G10H10S.json](https://github.com/user-attachments/files/32139405/config_entry-cozytouch-01M2A7WQGP3CFY9W8K2G10H10S.json)

---

jiuliano31 :

N'hésite pas à me dire si je peux aider pour trouver des correspondances avec le paramétrage du radiateur.
Julien

---

mathieuletyrant :

Tu peux installer cette version et me dire si c'est bon : https://github.com/mathieuletyrant/cozytouch-hacs/commit/52dde8023ddbf7f0782deb440bb90f4e63d5eaaf ?

---

mathieuletyrant :

@jiuliano31 Tu peux me dire ton setup ?
Tu as une box de connexion ? Et tout le matos que tu as, ce sont des radiateurs ?

---

mathieuletyrant :

Plutôt, si tu peux tester : https://github.com/mathieuletyrant/cozytouch-hacs/commit/13c51c4a6ed44cbf42d519a8a6ea597f18bb79ce
C'est quand même étrange : tu as les mêmes modelIds que moi (et moi, ce sont bien des clims), et toi, des radiateurs. La seule différence, c'est le hub…

---

jiuliano31 :

Quand tu dis "tester", ça veut dire qui faut que je copie les parties
vertes (et rouges ?) de code dans mes fichiers HA? Ou que je remplace les
fichiers par les tiens ?


Le sam. 12 sept. 2026, 11:53, Mathieu Le Tyrant ***@***.***>
a écrit :

> *mathieuletyrant* left a comment (gduteil/cozytouch#172)
> <https://github.com/gduteil/cozytouch/issues/172#issuecomment-5645155189>
>
> Plutôt, si tu peux tester : ***@***.***
> <https://github.com/mathieuletyrant/cozytouch-hacs/commit/13c51c4a6ed44cbf42d519a8a6ea597f18bb79ce>
> C'est quand même étrange : tu as les mêmes modelIds que moi (et moi, ce
> sont bien des clims), et toi, des radiateurs. La seule différence, c'est le
> hub…
>
> —
> Reply to this email directly, view it on GitHub
> <https://github.com/gduteil/cozytouch/issues/172?email_source=notifications&email_token=B4J4FCQJL4CQHMT3JOXNGD35OUMIXA5CNFSNUABFM5UWIORPF5TWS5BNNB2WEL2JONZXKZKDN5WW2ZLOOQXTKNRUGUYTKNJRHA42M4TFMFZW63VHNVSW45DJN5XKKZLWMVXHJLDGN5XXIZLSL5RWY2LDNM#issuecomment-5645155189>,
> or unsubscribe
> <https://github.com/notifications/unsubscribe-auth/B4J4FCV7665UUOIUD2KCXFD5OUMIXAVCNFSNUABFKJSXA33TNF2G64TZHM3TIOJSGQYDGNBZHNEXG43VMU5TKNBQGQ4TCNBTG44KC5QC>
> .
> Triage notifications, keep track of coding agent tasks and review pull
> requests on the go with GitHub Mobile for iOS
> <https://github.com/notifications/mobile/ios/B4J4FCU3JDJ6A57KAUAMHJD5OUMIXA5CNFSNUABFM5UWIORPF5TWS5BNNB2WEL2JONZXKZKDN5WW2ZLOOQXTKNRUGUYTKNJRHA42M4TFMFZW63VHNVSW45DJN5XKKZLWMVXHJKTGN5XXIZLSL5UW64Y>
> and Android
> <https://github.com/notifications/mobile/android/B4J4FCSBRN5NC7Q5YHE4VOD5OUMIXA5CNFSNUABFM5UWIORPF5TWS5BNNB2WEL2JONZXKZKDN5WW2ZLOOQXTKNRUGUYTKNJRHA42M4TFMFZW63VHNVSW45DJN5XKKZLWMVXHJLTGN5XXIZLSL5QW4ZDSN5UWI>.
> Download it today!
> You are receiving this because you were mentioned.Message ID:
> ***@***.***>
>


---

mathieuletyrant :

J'ai release la 2026.9.3
Va sur HACS, cozytouch et redowload tu devrais voir la nouvelle version.

Et d'ailleurs on devrait parler sur une issue sur mon repo github et pas celui là 🙂

---

jiuliano31 :

J'ai créé une issue sur github qui va bien. J'ai fait au mieux de ce que je
pouvais. :-)
Les radiateurs sont bien reconnus !! Merci !!!
Les commandes passent (petit délai de 2 ou 3 secondes mais c'est ok pour
moi).
J'ai qqes petites améliorations que je te ferai sur l'autre issue si ça te
va.

Merci ++
Julien


Le sam. 12 sept. 2026, 15:07, Mathieu Le Tyrant ***@***.***>
a écrit :

> *mathieuletyrant* left a comment (gduteil/cozytouch#172)
> <https://github.com/gduteil/cozytouch/issues/172#issuecomment-5646077041>
>
> J'ai release la 2026.9.3
> Va sur HACS, cozytouch et redowload tu devrais voir la nouvelle version.
>
> Et d'ailleurs on devrait parler sur une issue sur mon repo github et pas
> celui là 🙂
>
> —
> Reply to this email directly, view it on GitHub
> <https://github.com/gduteil/cozytouch/issues/172?email_source=notifications&email_token=B4J4FCUF7BVBIM3VZ55FHRD5OVDCLA5CNFSNUABFM5UWIORPF5TWS5BNNB2WEL2JONZXKZKDN5WW2ZLOOQXTKNRUGYYDONZQGQY2M4TFMFZW63VHNVSW45DJN5XKKZLWMVXHJLDGN5XXIZLSL5RWY2LDNM#issuecomment-5646077041>,
> or unsubscribe
> <https://github.com/notifications/unsubscribe-auth/B4J4FCTVLCWRDWIZUBTLCET5OVDCLAVCNFSNUABFKJSXA33TNF2G64TZHM3TIOJSGQYDGNBZHNEXG43VMU5TKNBQGQ4TCNBTG44KC5QC>
> .
> Triage notifications, keep track of coding agent tasks and review pull
> requests on the go with GitHub Mobile for iOS
> <https://github.com/notifications/mobile/ios/B4J4FCU5O4UTGBZ6RJJFS5T5OVDCLA5CNFSNUABFM5UWIORPF5TWS5BNNB2WEL2JONZXKZKDN5WW2ZLOOQXTKNRUGYYDONZQGQY2M4TFMFZW63VHNVSW45DJN5XKKZLWMVXHJKTGN5XXIZLSL5UW64Y>
> and Android
> <https://github.com/notifications/mobile/android/B4J4FCU5CVBCMXEZMRMLVG35OVDCLA5CNFSNUABFM5UWIORPF5TWS5BNNB2WEL2JONZXKZKDN5WW2ZLOOQXTKNRUGYYDONZQGQY2M4TFMFZW63VHNVSW45DJN5XKKZLWMVXHJLTGN5XXIZLSL5QW4ZDSN5UWI>.
> Download it today!
> You are receiving this because you were mentioned.Message ID:
> ***@***.***>
>


---

kfurgerot :

Bonjour,

J ai le meme problème avec ma cozybox.
La dernière version et mes radiateurs sont reconnus en clim.

Merci.

Karl

---

mathieuletyrant :

@kfurgerot tu utilises quel version ?

---

kfurgerot :

J utilise la version 1.4.0

![Screenshot_20261114_102040_Home Assistant.jpg](https://github.com/user-attachments/assets/1542d63a-e324-4431-978d-f377fdbc977c)



---

kfurgerot :

Il détecte tout comme des climatisateur

![Screenshot_20261114_102120_Home Assistant.jpg](https://github.com/user-attachments/assets/24c79edc-33f6-4576-8937-6ef15f567675)

Merci pour ton aide.





---

kfurgerot :

Mes radiateurs sont des gyala et l autre un syrthis.

Merci pour ton aide

---

mathieuletyrant :

Essaye cette version : https://github.com/mathieuletyrant/cozytouch-hacs

(Tu devras supprimer l'ancienne intégration)

---

kfurgerot :

Ok je vais essayer et te faire un retour.
Merci

---

kfurgerot :

Alors apres installation j ai une nouvelle entité zone 1 mais je ne sais pas a quoi cela correspond.

Je n ai pas le détail par radiateur.
Et les chiffres n ont pas l air de correspondre avec ce que renvoie l application cozytouch

![Screenshot_20261114_225503_Home Assistant.jpg](https://github.com/user-attachments/assets/1ceca61b-3010-41a4-94bd-13e5d5f17c76)

![Screenshot_20261114_225700_Home Assistant.jpg](https://github.com/user-attachments/assets/7945bdab-493a-4aac-a260-4006cd6e9216)

![Screenshot_20261114_225648_Cozytouch.jpg](https://github.com/user-attachments/assets/7e3a2170-ea2d-467d-8a31-e9700538861c)






