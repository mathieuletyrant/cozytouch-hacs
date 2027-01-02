# Device report: Atlantic Riviera 2 mixte

astrmn :

### What the device is

Salut, 

J'ai un sèche serviettes connecté [Atlantic Riviera 2 mixte](https://www.thermor.fr/produits/seche-serviettes/seche-serviettes-mixte/riviera-2-mixte/490235). Il a la particularité de pouvoir soit chauffer individuellement en électrique avec programmation interne, soit être paramétré de sorte à suivre la consigne d'un thermostat central via un circuit de chauffage à eau (fonctionnement avec chauffage central).
Actuellement, il est réglé de sorte à suivre la consigne du thermostat central, d'où le fait de n'avoir aucune donnée dans l'application Cozytouch. Si je passe en chauffage électrique, dans ce cas je peux modifier la consigne de chauffage via l'application.

<img width="415" height="369" alt="Capture d’écran 2027-01-02 à 12 46 06" src="https://github.com/user-attachments/assets/c1e20c9c-abe9-4068-8d19-0845a8490ffb" />

Je ne suis actuellement pas sur place, je ne peux donc pas faire de manipulations pour voir des changements dans les fichiers diagnostiques. En revanche, je pense aller sur place courant du mois, donc n'hésites pas à me dire ce que je devrai faire une fois sur place.

Merci et bonne année!

### What is missing or wrong

Dans l'intégration Overkiz j'ai une carte climate pour ce chauffage. L'affiche est certe "faux" actuellement, car le chauffage est en mode fonctionnement avec chauffage central. La carte devrait donc rien afficher, comme dans l'application.
Dans l'intégration Cozytouch, je n'ai aucune carte climate.

Ci-joint des screenshots des deux intégrations:
Cozytouch:
<img width="1182" height="723" alt="Capture d’écran 2027-01-02 à 12 39 40" src="https://github.com/user-attachments/assets/41d7117f-d426-4a66-9914-b001bf2f3e17" />
Overkiz:
<img width="1179" height="777" alt="Capture d’écran 2027-01-02 à 12 39 22" src="https://github.com/user-attachments/assets/1211f2c1-07b6-4e24-b7ab-772c5c14f273" />
<img width="397" height="522" alt="Capture d’écran 2027-01-02 à 12 39 29" src="https://github.com/user-attachments/assets/26fa9a9d-9263-4c02-afba-2d267749af6b" />
<img width="563" height="579" alt="Capture d’écran 2027-01-02 à 12 58 13" src="https://github.com/user-attachments/assets/3d122151-ec54-4d1a-97e1-548afe530d51" />
<img width="154" height="228" alt="Capture d’écran 2027-01-02 à 12 58 36" src="https://github.com/user-attachments/assets/907e6229-0a58-4dcb-b699-c30c2de0b027" />
<img width="156" height="192" alt="Capture d’écran 2027-01-02 à 12 58 44" src="https://github.com/user-attachments/assets/a00be2c7-d5fc-43f2-b05f-c9bb0ab501f1" />


### What the Cozytouch app offers for it

Boost,
Température relevée,
Consigne,
....

### Screenshots of the Cozytouch app

<img width="603" height="1311" alt="IMG_7450" src="https://github.com/user-attachments/assets/0088b5b4-897c-4e8e-be0d-a02a2aacbc4f" />

### Diagnostics

Diagnostique Overkiz: [overkiz-01MBB2JPPD50JQBF4C5EQ8B63C-Salle de Bain-4cb32170219737d408992d9525f921cd.json](https://github.com/user-attachments/files/37100253/overkiz-01MBB2JPPD50JQBF4C5EQ8B63C-Salle.de.Bain-4cb32170219737d408992d9525f921cd.json)

Diagnostique Cozytouch_cloud: [config_entry-cozytouch_cloud-01MBB1GJ537RNQCKGSMCFYVH5P.json](https://github.com/user-attachments/files/37100256/config_entry-cozytouch_cloud-01MBB1GJ537RNQCKGSMCFYVH5P.json)

### Versions

HA 2026.12.4, Cozytouch 2027.1.8

---

mathieuletyrant :

Salut @astrmn 
Le protocole Overkiz est assez nouveau sur l'intégration, donc désolé du problème :) 
Je t'ai préparé une version beta `2000.1.1b353`, tu peux l'essayer ? 

Sur place, essaie le boost depuis HA, puis passe le sèche-serviette en électrique, vérifie les modes et la consigne, et envoie-moi un diagnostic dans cette position.


---

astrmn :

Pas besoin de t'excuser. Merci à toi de permettre l'intégration ;-)

j'ai testé la V2000.1.1b353 et ça semble fonctionner. À distance je ne peux pas lancer la commande boost, que ce soit via Cozytouch ou HA. J'ai le message d'erreur BAD_MAC_ERROR depuis un certain moment. Je pense que je dois rappareiller le radiateur avec mon Application.

Quand je serai sur place, je ferai les test et te fournirai le fichier diagnostique. Merci déjà pour la première partie!

---

mathieuletyrant :

Yes parfait, j'attends ton retour avant de publier ça :) 
