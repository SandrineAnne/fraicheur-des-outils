# Fraîcheur des outils

**Un outil juste aujourd'hui peut être faux dans six mois, sans que rien ne le montre.** Ce dépôt surveille les dates de péremption d'une dizaine d'outils publics, et prévient avant.

### [Voir l'état des outils](https://sandrineanne.github.io/fraicheur-des-outils/)

![Une frise du temps : chaque donnée est une étiquette posée à sa date limite](images/frise.webp)

## L'idée, en trois gestes

| | Ce que fait le robot | Pourquoi |
|---|---|---|
| **1. Lire l'étiquette** | Il lit la date écrite **dans** chaque outil. | Une date recopiée à la main finit par mentir. |
| **2. Voyager dans le temps** | Il ouvre chaque page en réglant l'horloge à aujourd'hui, puis à 3 mois, 6 mois, 1 an et 2 ans. | Une panne prévue pour avril se voit dès décembre. |
| **3. Prévenir** | Il refait la page et ouvre un signalement s'il y a quelque chose à regarder. Il le ferme quand tout est revenu au vert. | Personne n'a à y penser. |

Il passe chaque jour. Il ne modifie jamais les autres dépôts : il en prend une copie en lecture.

![Chaque outil avec son état, ses dates et ce qui est à regarder](images/outils.webp)

## Lire les couleurs

- 🟢 **À jour** : aucune date limite proche.
- 🟡 **À revoir** : une date approche, ou l'outil ne préviendrait pas quand ses données seront dépassées.
- 🔴 **À traiter** : date passée, introuvable ou contradictoire, erreur dans une page, site qui ne répond pas.
- ⚪ **Sans date** : l'outil ne contient pas de donnée datée.

Le vert parle des dates, pas de l'exactitude d'un chiffre. Et une loi peut changer avant la date prévue.

## Quand un signalement arrive

1. L'ouvrir : le tableau dit quel outil, quelle donnée, quelle date.
2. Mettre à jour la donnée **dans l'outil**, avec sa date.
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

## Le reprendre pour d'autres outils

Copier ce dépôt, changer `proprietaire` et la liste dans `outils.json`, l'adresse en bas de `gabarit/index.html`, puis **Settings**, **Pages**, **Source : GitHub Actions**.

Essayer sur un ordinateur (Python 3.11 ou plus) :

```
pip install playwright && playwright install chromium
python3 tests/test_controler.py
python3 controler.py <dossier contenant les copies des dépôts>
```

## Limites

- Le robot cherche les avertissements sur l'écran d'ouverture, pas dans tous les parcours.
- Une donnée absente de `outils.json` n'est pas surveillée.
- Si le robot s'arrête, la page le dit au bout de trois jours.

Code sous licence [EUPL 1.2](LICENSE). Police Figtree sous [licence OFL](gabarit/LICENCE-Figtree.txt).
