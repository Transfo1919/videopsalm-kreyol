# videopsalm-kreyol

Nettoyer les recueils de chants de [VideoPsalm](https://www.videopsalm.org/) et passer les chants créoles haïtiens à l'**orthographe moderne** (IPN), sans retaper un seul chant.

> Écrit pour une église qui projette ses chants avec VideoPsalm depuis des années : son recueil « maison » avait gonflé à plus de 1 000 chants, avec des doublons des recueils officiels et un créole écrit de dix façons différentes (*mouin / mwen*, *gnou / yon*, *Jézu / Jezi*…).

## Ce que fait l'outil

| Commande | Rôle |
|---|---|
| `doublons` | Compare le recueil maison aux recueils officiels **et à lui-même**. Produit deux CSV à décider : chaque ligne indique la ressemblance (mots communs, premier couplet, titre) et une décision proposée. |
| `relecture` | Convertit tous les chants créoles et génère une **page HTML avant / après** à envoyer à un relecteur. Il coche « Correct » ou écrit la bonne version, puis exporte ses remarques. |
| `appliquer --simulation` | Fait tout le travail en mémoire, vérifie que chaque recueil se relit, n'écrit rien. |
| `appliquer` | Écrit pour de vrai, après une sauvegarde automatique. |
| `convertir "…"` | Convertit une phrase, pour essayer. |

![Le parcours](docs/img/workflow.png)

### Règles de décision des doublons

- **Officiel d'abord** : si un chant du recueil maison existe dans un recueil officiel, c'est la version officielle qu'on garde.
- **Doublon interne** : entre deux versions du même chant dans le recueil maison, on garde **la plus fournie** (le plus de couplets) et elle prend **le titre le plus connu** (celui de la version la plus projetée dans les agendas).
- Doublon « sûr » : ≥ 60 % de mots en commun, ou premier couplet identique à 85 %. En dessous, le CSV marque « à vérifier » : un humain tranche.

## Le passage au créole moderne

![Le convertisseur](docs/img/conversion.png)

**Règle d'or : mêmes mots, même sens, même nombre de syllabes.** Seule l'écriture change ; le chant se chante exactement comme avant.

| Ancienne écriture | Moderne | Règle |
|---|---|---|
| mouin, moin | mwen | dictionnaire |
| gnou, oun | yon | dictionnaire |
| Jézu, Jézi | Jezi | dictionnaire |
| Ségnè | Senyè | dictionnaire |
| té, lé, sé | te, lè, se | accents : seuls `è` et `ò` existent |
| ban-m, pou-m | ban m, pou m | pronom détaché |
| nan-m (l'âme) | nanm | nasale, pas un pronom |
| map, lap | m ap, l ap | expressions |
| oua, ié, gn, in | wa, ye, ny, en | règles d'écriture |
| *Mon âme te loue* | inchangé | les lignes en **français** sont repérées et laissées telles quelles |

Le dictionnaire est dans [`videopsalm_kreyol/dictionnaire.json`](videopsalm_kreyol/dictionnaire.json) (environ 280 mots modernes, 490 anciennes graphies) : on l'enrichit sans toucher au code.

```
$ python -m videopsalm_kreyol convertir "Mouin vlé chanté pou Jézu-Kri, paské li sové nan-m mouin"
Mwen vle chante pou Jezikri, paske li sove nanm mwen
```

### La page de relecture

![Page de relecture](docs/img/relecture.png)

Seules les lignes modifiées apparaissent. Les réponses restent dans le navigateur du relecteur, qui peut fermer la page et revenir.

## Résultat réel

Sur le recueil de l'église :

- **1 004 → 717 chants** (doublons des recueils officiels et doublons internes retirés) ;
- environ **19 700 corrections** d'orthographe dans le recueil maison et les recueils officiels créoles ;
- tout relu et validé par une personne créolophone avant d'écrire ;
- les anciens agendas fonctionnent toujours (ils gardent leur propre copie des chants).

## Sécurité

- **Refuse d'écrire si VideoPsalm est ouvert** : il réécrirait ses recueils en quittant et écraserait le travail.
- **Sauvegarde automatique** de tout le dossier `SongBooks` dans `travail/sauvegarde-<date>/` avant chaque écriture. Pour revenir en arrière : VideoPsalm fermé, recopier ce dossier.
- **Édition chirurgicale** : le fichier n'est jamais réécrit entièrement, seuls les textes changés sont remplacés. Tout le reste (mise en forme, réglages, identifiants) reste au caractère près.
- Après écriture, chaque recueil est **relu** et le nombre de chants vérifié.
- La date de version du recueil est mise à jour pour que VideoPsalm préfère le fichier modifié à une ancienne copie.
- Les recueils **protégés** (chiffrés par leur éditeur) ne sont ni ouverts ni modifiés. Pour les doublons, l'outil les compare à travers les copies présentes dans les agendas.

## Installation et utilisation

Python 3.9 ou plus récent, sous Windows (là où tourne VideoPsalm).

```
pip install -r requirements.txt
copy config.example.json config.json      # puis adapter les chemins
```

`config.json` :

| Clé | Sens |
|---|---|
| `dossier_videopsalm` | le dossier de données de VideoPsalm (contient `SongBooks`) |
| `dossier_agendas` | où sont rangés les agendas `.vpagd` (sert à savoir quels chants sont projetés) |
| `recueil_maison` | le fichier du recueil de l'église, dans `SongBooks` |
| `recueils_creoles` | abréviations des recueils officiels créoles à moderniser aussi |
| `dossier_travail` | où écrire les CSV, la page de relecture et les sauvegardes |

Puis :

```
python -m videopsalm_kreyol doublons          # remplir la colonne « decision » des CSV
python -m videopsalm_kreyol relecture         # envoyer travail/relecture.html au relecteur
python -m videopsalm_kreyol appliquer --simulation
python -m videopsalm_kreyol appliquer         # VideoPsalm fermé
```

### Essayer sans risque

Un faux VideoPsalm, avec des chants inventés, est fourni :

```
python exemple/creer_exemple.py
python -m videopsalm_kreyol --config exemple/config.json doublons
python -m videopsalm_kreyol --config exemple/config.json relecture
```

### Tests

```
python -m unittest discover tests
```

Le convertisseur a aussi été vérifié contre la version utilisée en vrai : 0 différence sur près de 28 000 lignes.

## Recueils protégés : passer par l'interface de VideoPsalm

Certains recueils (`.vpc`) sont protégés : l'outil ne peut pas les lire ni les écrire directement, et il ne cherche pas à les déchiffrer. On peut quand même les corriger comme on le ferait à la main dans VideoPsalm, mais en automatique : le dossier [interface/](interface/) contient trois scripts qui pilotent l'interface.

1. **Lire** les chants (copier les paroles de chaque chant) :
   ```powershell
   powershell -STA -Command "& .\interface\lire_recueils.ps1 -Livres 4,5 -Sortie chants.jsonl"
   ```
   `-Livres` donne les numéros des recueils dans l'arbre de VideoPsalm (0 = le premier).
2. **Préparer** le plan et la page de relecture :
   ```powershell
   python interface\preparer_plan.py chants.jsonl plan.json relecture.html [--francais codes.txt]
   ```
   Les chants en français sont laissés de côté. Pour ceux que le détecteur rate, on les liste dans `codes.txt` (`ABR 12`, un par ligne).
3. **Écrire** les chants corrigés (colle paroles et titre) :
   ```powershell
   powershell -STA -Command "& .\interface\ecrire_recueils.ps1 -Plan plan.json -Livres 4,5"
   ```
   Si un recueil est trié par titre, l'ordre change pendant l'écriture : utiliser plutôt `-Codes "ABR 12","ABR 13"`, qui cherche chaque chant par son titre.
4. **Enregistrer** : fermer VideoPsalm et répondre **Oui** à « Enregistrer les recueils ? ». Le fichier reste protégé.

À savoir :
- Sauvegardez les `.vpc` avant de commencer.
- Les positions de clic sont prévues pour VideoPsalm 1.26 en plein écran 1920×1080.
- Ne touchez ni la souris ni le clavier pendant que le script tourne. S'il perd VideoPsalm (une autre fenêtre passe devant), il s'arrête tout de suite au lieu de cliquer ailleurs.
- Avant de coller un chant, le script vérifie que les paroles affichées sont bien celles lues au départ ; sinon il le saute. Tout est noté dans `ecriture.log`.

## Limites

- Le convertisseur se trompe parfois sur un mot rare ou un nom propre : **la relecture humaine n'est pas optionnelle**. Les erreurs trouvées se corrigent dans le dictionnaire.
- Seul le créole haïtien est traité ; d'autres créoles ont d'autres conventions.
- Testé avec VideoPsalm 1.26.

## Licence

MIT. Aucun chant n'est inclus dans ce dépôt : les textes appartiennent à leurs auteurs et éditeurs.
