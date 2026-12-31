# Fraîcheur des outils

<p align="center">
<a href="https://sandrineanne.github.io/fraicheur-des-outils/"><img src="https://sandrineanne.github.io/images/boutons/ouvrir.png" width="200" alt="Voir l'état des outils, sans compte"></a>
<a href="https://sandrineanne.github.io/mettre-a-jour/#autres"><img src="https://sandrineanne.github.io/images/boutons/mettre-a-jour.png" width="200" alt="Mettre à jour, pas à pas, sans rien casser"></a>
<a href="https://sandrineanne.github.io/ecrire/?outil=page"><img src="https://sandrineanne.github.io/images/boutons/aide.png" width="200" alt="Poser une question sur une carte postale"></a>
</p>

<p align="center"><b>Première visite ici ?</b> Rien à comprendre, rien à casser, pas de compte à créer. <a href="https://sandrineanne.github.io/premiere-visite/">GitHub, en deux minutes</a></p>

**Un outil juste aujourd'hui peut être faux dans six mois, sans que rien ne le montre.** Ce dépôt surveille les dates de péremption d'une dizaine d'outils publics, et la forme des sources où ils prennent leurs données. Il prévient avant.

### [Voir l'état des outils](https://sandrineanne.github.io/fraicheur-des-outils/)

![Une frise du temps : chaque donnée est une étiquette posée à sa date limite](images/frise.webp)

## L'idée, en quatre gestes

| | Ce que fait le robot | Pourquoi |
|---|---|---|
| **1. Lire l'étiquette** | Il lit la date écrite **dans** chaque outil. | Une date recopiée à la main finit par mentir. |
| **2. Voyager dans le temps** | Il ouvre chaque page en réglant l'horloge à aujourd'hui, puis à 3 mois, 6 mois, 1 an et 2 ans. | Une panne prévue pour avril se voit dès décembre. |
| **3. Sonner chez les sources** | Il demande à chaque source publique si elle répond, et si ses colonnes portent toujours le même nom. | Un ministère renomme une colonne : autant le savoir avant la prochaine mise à jour. |
| **4. Prévenir** | Il refait la page et ouvre un signalement s'il y a quelque chose à regarder. Il le ferme quand tout est revenu au vert. | Personne n'a à y penser. |

Il passe chaque jour. GitHub saute parfois un passage : quatre créneaux sont prévus, le premier qui réussit suffit. Il ne modifie jamais les autres dépôts : il en prend une copie en lecture.

![Chaque outil avec son état, ses dates et ce qui est à regarder](images/outils.webp)

## Lire les couleurs

- 🟢 **À jour** : aucune date limite proche.
- 🟡 **À revoir** : une date approche, ou l'outil ne préviendrait pas quand ses données seront dépassées.
- 🔴 **À traiter** : date passée, introuvable ou contradictoire, erreur dans une page, site qui ne répond pas.
- ⚪ **Sans date** : l'outil ne contient pas de donnée datée.

Le vert parle des dates, pas de l'exactitude d'un chiffre. Et une loi peut changer avant la date prévue.

## Une source change : que se passe-t-il ?

**Aucun outil ne s'arrête.** Les données sont déjà dedans. L'outil passe au jaune, et le signalement nomme la source et la colonne.

![Un outil et ses onze sources, toutes en forme](images/sources.webp)

| Ce qui arrive | Ce que dit le robot |
|---|---|
| Une colonne change de nom | Le jour même, avec son nom |
| Un fichier disparaît du catalogue, une adresse ne mène plus nulle part | Le jour même, ou le lendemain |
| Une source ne répond pas | Le premier jour, elle est comptée à part, sans alerte. Le deuxième, l'alerte part |
| Une colonne s'ajoute, l'ordre change | Rien : sans conséquence |

Seule la description de la source est demandée, jamais le fichier entier. Le registre est dans [`sources.json`](sources.json), le programme dans [`sources.py`](sources.py).

Les deux sites « Vivre dans » n'y figurent pas. Ils relisent leurs sources chaque jour, avec leur propre contrôle, qui regarde aussi [le contenu des colonnes](https://github.com/SandrineAnne/vivre-dans-un-territoire/blob/main/references/robot-et-autonomie.md).

## Quand un signalement arrive

1. L'ouvrir : le tableau dit quel outil, quelle donnée, quelle date, ou quelle source.
2. Mettre à jour la donnée **dans l'outil**, avec sa date. Pour une source, écrire le nouveau nom de la colonne dans le programme de l'outil, puis dans `sources.json`.
3. Rien à faire ici : au passage suivant, la couleur change toute seule. Pour ne pas attendre : onglet **Actions**, « Contrôler la fraîcheur », **Run workflow**.

## Ajouter un outil

Tout est dans [`outils.json`](outils.json). Une étiquette dit où lire la date, jamais la date elle-même :

```json
{ "id": "seuils", "nom": "Seuils des marchés publics", "nature": "droit",
  "limite": { "fichier": "src/coeur/seuils.js", "motif": "valables jusqu'au : (\\d{4}-\\d{2}-\\d{2})" },
  "pourquoi": "Dernier jour couvert par les textes cités.", "lien": "https://…" }
```

- `limite` : l'outil contient une date de fin.
- `date` et `delai` : l'outil contient la date de ses données ; le délai, en jours, est un choix, à expliquer dans `pourquoi`.
- `memes` : d'autres endroits où la même date doit être écrite. S'ils se contredisent, c'est rouge.
- `avertit`, sur une page : les mots que l'outil doit afficher quand la donnée est dépassée.

Une source s'ajoute dans [`sources.json`](sources.json), sous le nom du dépôt :

```json
{ "nom": "Comptes des communes", "producteur": "OFGL", "genre": "ods",
  "portail": "https://data.ofgl.fr", "jeu": "ofgl-base-communes",
  "colonnes": ["exer", "siren", "agregat", "montant"] }
```

`genre` vaut `ods` (portail Opendatasoft), `csv` (fichier plat), `datagouv` (fichier retrouvé par son titre) ou `json` (petite réponse d'exemple).

## Le reprendre pour d'autres outils

Copier ce dépôt, changer `proprietaire` et la liste dans `outils.json`, les sources dans `sources.json`, l'adresse en bas de `gabarit/index.html`, puis **Settings**, **Pages**, **Source : GitHub Actions**.

Essayer sur un ordinateur (Python 3.11 ou plus) :

```
pip install playwright && playwright install chromium
python3 tests/test_controler.py && python3 tests/test_sources.py
python3 controler.py <dossier contenant les copies des dépôts>
```

## Limites

- Le robot cherche les avertissements sur l'écran d'ouverture, pas dans tous les parcours.
- Une donnée absente de `outils.json`, une source absente de `sources.json` ne sont pas surveillées.
- Le test des sources regarde les noms des colonnes, pas ce qu'il y a dedans. Les contrôles de chaque outil s'en chargent au moment de la mise à jour.
- Si le robot s'arrête, la page le dit au bout de trois jours.

Code sous licence [EUPL 1.2](LICENSE). Police Figtree sous [licence OFL](gabarit/LICENCE-Figtree.txt).
