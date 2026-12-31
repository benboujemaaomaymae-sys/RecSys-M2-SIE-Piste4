# EduRec — Piste 4 : vie privée par conception

Prototype de recommandation éducative hybride, réalisé à partir du cours et du sujet de mini-projet fournis. La Piste 4 du sujet porte sur la vie privée par conception (Loi 09-08), avec recommandation sur l’appareil et apprentissage fédéré comme architectures explorées.

## Lancer le site

Python 3.10 ou plus récent :

```powershell
cd "C:\Users\hp\Desktop\project pist4 module de system de recommandation"
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Ouvrir `http://127.0.0.1:8000` pour l’espace étudiant ou `http://127.0.0.1:8000/admin` pour le tableau administrateur. L’API FastAPI est documentée sous `/docs`. Le serveur écoute sur localhost et désactive les journaux d’accès Uvicorn pour cette démo.

## Jeu de données public OULAD

La source de travail est le jeu de CSV OULAD fourni dans `data/` (ou, si tu le places dans un sous-dossier, `data/Oulad/`). Le notebook et le script ETL lisent seulement `studentVle.csv` et `vle.csv`; les autres tables fournies restent inutilisées. Les sept CSV présents ont été comparés aux tables du fichier Figshare officiel : les valeurs correspondent après normalisation de `?` et des cellules vides comme marqueurs de valeurs manquantes; `studentVle.csv` correspond octet par octet. La provenance et la citation sont dans [`data/SOURCE.md`](data/SOURCE.md). Une archive ZIP officielle peut aussi servir de source de secours si elle se trouve dans `data/raw/anonymisedData.zip`.

La préparation agrège les clics positifs et remplace les identifiants source par des clés hachées avec un sel aléatoire non conservé. Elle produit environ 1 960 496 paires apprenant-ressource, 26 074 profils pseudonymisés et 6 268 ressources avec interaction. Les clics sont des signaux implicites d’exposition; ils ne prouvent ni satisfaction ni apprentissage.

Pour refaire les tables depuis le dossier OULAD extrait :

```powershell
python scripts/prepare_data.py
python scripts/build_ondevice_model.py
```

## Notebook d’entraînement Jupyter

Le notebook [`notebooks/entrainement_modele.ipynb`](notebooks/entrainement_modele.ipynb) reprend le pipeline complet depuis les CSV OULAD : agrégation des clics, pseudonymisation, séparation train/test, entraînement item-item cosinus, comparaison Popularité / Item-CF / SVD / Hybride + MMR sur les mêmes utilisateurs test, puis entraînement final sur toutes les interactions pour exporter le modèle du site. Les sorties comparatives sont enregistrées dans le notebook.

Après l’installation des dépendances, l’ouvrir avec :

```powershell
python -m pip install -r requirements.txt
python -m notebook notebooks/entrainement_modele.ipynb
```

Si Python répond `No module named notebook`, Jupyter n’est pas installé dans cet interpréteur. Installez-le explicitement avec `python -m pip install notebook`, puis relancez `python -m notebook notebooks/entrainement_modele.ipynb`. Le `\` final ne doit pas être ajouté à la commande.

Dans Jupyter, utiliser **Restart Kernel and Run All Cells** pour refaire le traitement complet et régénérer `data/processed/ondevice_catalog.json` et `data/processed/item_neighbors.json`.

## Architecture Piste 4

```text
Navigateur / FastAPI locale
  ├── Télécharge catalogue public et voisins OULAD pré-calculés
  ├── Profil, historique, retours et classement Top-K dans localStorage
  ├── MMR contrôlé par λ sur l’appareil
  └── Option de compteurs techniques agrégés, sans ID ni item
             │
             ├── API FastAPI : catalogue, modèle statique, métriques admin
             └── Feature Store SQLite : attributs publics + télémétrie agrégée
```

L’onboarding comporte un consentement local, un choix de module et 3 à 5 préférences de types de ressources. Les préférences, ressources marquées, feedbacks et historique restent dans le navigateur et peuvent être effacés via **Effacer mon profil**. Le serveur n’accepte dans `/api/telemetry` qu’un type d’événement et une latence facultative; aucun identifiant, item ou texte libre n’est accepté. La télémétrie est facultative.

Le modèle public contient une similarité cosinus entre ressources calculée offline depuis OULAD. Le navigateur combine les voisins de l’historique local, les types choisis, la popularité et un reranking MMR. Le curseur λ contrôle la pertinence et la diversité. Les utilisateurs sans historique peuvent utiliser le classement de popularité et les préférences d’initialisation.

L’architecture utilise un **switching** entre popularité sans profil personnalisé et moteur hybride après consentement et initialisation. Dans le mode personnalisé, les signaux sont ensuite combinés par pondération. Le profil et l’historique restent strictement côté navigateur.

## Benchmark offline

```powershell
python scripts/evaluate.py
```

Le script fixe un cutoff commun au 80e percentile de `last_day` pour chaque module-présentation; le même cutoff s’applique à tous ses apprenants. Les paires dont la dernière activité est après ce seuil sont exclues du train. Il compare popularité, Item-CF, TF-IDF contenu et hybride par Precision@10, Recall@10, nDCG@10, Hit Rate@10 et MRR@10, plus couverture, ILD, nouveauté, exposition par type et latence. Résultats dans `reports/generated/evaluation.json`; ils sont descriptifs du public OULAD et ne mesurent pas un effet pédagogique.

## FedAvg pédagogique

```powershell
python scripts/simulate_fedavg.py
```

La simulation forme huit clients synthétiques à partir de séquences OULAD, entraîne localement un classifieur softmax de prédiction du prochain type d’activité et agrège ses poids avec FedAvg. Elle reste une simulation sur un ordinateur : pas d’appareils TN/TA, d’agrégation sécurisée ou de confidentialité différentielle.

## Tableau administrateur et observabilité

`/admin` affiche les résultats OULAD offline, l’état ETL, les comparaisons de l’étude et la latence. Le panneau d’étude lit l’API du site hébergé, même quand le tableau est ouvert sur localhost, afin d’afficher les interactions des étudiants en ligne. Les événements d’une instance étudiante locale restent dans sa propre base et ne sont pas ajoutés au relevé hébergé.

Au relevé du site hébergé pendant la revue du 30 décembre 2026, l’API déclarait 25 participations consenties et 239 événements, mais le modèle terrain n’était pas publié et l’ETL portait l’état « À recalculer après retrait ». Ces compteurs sont un instantané vivant, pas un résultat final. La base locale du dépôt contenait 1 participation et 7 événements lors de la revue; ils ne sont pas affichés par le panneau d’étude qui lit le site hébergé.

Le protocole TN/TA est implémenté dans l’application, avec affectation aléatoire persistante A/B et collecte des événements consentis. La validation institutionnelle et la conformité du protocole doivent être documentées séparément. La comparaison est exploratoire; l’effectif est faible et l’allocation n’est pas stratifiée par TN/TA. Les routes `/recommend/{user_id}` et `/feedback` ne sont pas utilisées, car le classement et le profil personnel restent dans le navigateur.

Un protocole de préparation est dans [`docs/protocole_terrain.md`](docs/protocole_terrain.md). `scripts/randomize_field_arms.py` prépare une attribution A/B équilibrée à partir de codes opaques de participants consentants. Le modèle vide [`data/field/interactions_template.csv`](data/field/interactions_template.csv) et `scripts/validate_field_data.py` définissent le schéma minimal, contrôlent les contraintes d’effectif/consentement/bras A-B et produisent un résumé agrégé sans codes participants. Ces outils ne contiennent pas et ne créent pas de données d’étudiants, et l’interface web n’affecte pas encore les utilisateurs à un bras automatiquement.

## Structure

- `app.py` : API REST FastAPI et pages locales.
- `src/feature_store.py` : Feature Store SQLite d’items publics et télémétrie agrégée.
- `static/index.html`, `static/app.js`, `static/site.css` : application étudiante et moteur local.
- `static/admin.html`, `static/admin.js` : tableau administrateur.
- `data/` : CSV OULAD et provenance dans `SOURCE.md`.
- `data/processed/` : interactions pseudonymisées, catalogue public, voisins d’items et Feature Store.
- `scripts/prepare_data.py`, `build_ondevice_model.py`, `evaluate.py`, `simulate_fedavg.py` : ETL, modèle, benchmark et simulation.
- `notebooks/entrainement_modele.ipynb` : notebook Jupyter reproductible, déjà exécuté sur OULAD.
- `notebooks/04_comparaison_oulad_terrain.ipynb` : compare le benchmark OULAD avec le résumé agrégé TN/TA récupéré à l’exécution depuis l’API.
- `docs/protocole_terrain.md`, `data/field/interactions_template.csv`, `scripts/randomize_field_arms.py`, `scripts/validate_field_data.py` : protocole préparatoire, randomisation et validation des futures données consenties.
- `reports/rapport_piste4.md` : rapport éditable selon le gabarit.

## Limites de déploiement

Ce prototype tourne en local. Un déploiement institutionnel nécessite HTTPS, authentification et contrôle d’accès administrateur, gestion des clés, revue juridique/conformité, rétention définie, mécanisme de suppression et validation de l’architecture FL. OULAD ne fournit pas les titres pédagogiques ni les liens du LMS : l’interface affiche des identifiants de ressource et types d’activité.

## Rapport final

La version de référence et modifiable du rapport complet est `reports/rapport_piste4.md`; les versions HTML et PDF de lecture sont `reports/rapport_piste4.html` et `reports/rapport_piste4.pdf`.
Après toute mise à jour du Markdown, régénérer les versions HTML/PDF et vérifier leur rendu.
Les figures et captures se trouvent dans `reports/figures/`.

Le benchmark inclut une variante expérimentale à 75 % de popularité, 20 % de CF et 5 % de type, sans MMR.
Ses résultats figurent dans `reports/generated/evaluation.json`. Elle reste hors du moteur servi.
Les poids sont exploratoires et nécessitent une validation temporelle distincte avant adoption.

## Expériences complémentaires

Consultez [les résultats SVD, ablation et simulation DP](reports/experiences_complementaires.md).

```powershell
python scripts/extended_experiments.py --seeds 0,1,2 --users 200
```

Ces expériences sont hors ligne. La simulation DP ne protège pas les fichiers de métriques et ne constitue pas une garantie de confidentialité du site.


## Mise à jour du moteur local et fédéré

L’accueil classe les cours de démonstration choisis avec les notes locales et MMR. Les correspondances entre ces cours et les codes OULAD sont indicatives. La section « Activités OULAD recommandées » utilise les vrais identifiants, les voisins d’items pré-calculés et la popularité. Sans historique, elle utilise la popularité. Avec historique, elle combine voisins et types, dont la prédiction FedAvg. Elle exclut les ressources marquées ou masquées. Les identifiants OULAD ne donnent pas accès aux contenus du LMS.

Le tableau admin permet de modifier λ et de choisir la prédiction fédérée bruitée ou sans bruit. Les réglages sont partagés par les navigateurs et enregistrés dans data/processed/recommendation_settings.json. Les mesures de latence P50/P95 portent sur le temps de traitement serveur des dernières requêtes API observées, hors admin. Le diagnostic JS affiché compare les distributions OULAD train/test, sans mesure de dérive de concept en terrain.

### FedAvg et bruit gaussien

Le script simule huit clients sur OULAD pendant cinq tours et exporte les modèles avec et sans bruit. L’expérience bruitée borne la norme L2 des mises à jour client à 1, puis ajoute un bruit gaussien de multiplicateur 2 à la somme. La borne ε publiée est théorique, sous les hypothèses indiquées dans le rapport JSON. La simulation utilise une graine publique et publie des métriques non protégées. Elle ne garantit donc pas la confidentialité des artefacts.

Dans la section OULAD, un volontaire ayant marqué trois activités peut consentir à une mise à jour calculée dans son navigateur. Le serveur reçoit un identifiant aléatoire local et la mise à jour, la borne et agrège trois contributions avant d’ajouter le bruit. Le modèle agrégé est conservé dans data/processed/federated_live.json. Les contributions individuelles sont gardées en mémoire jusqu’à la fin du tour. Le prototype limite l’expérience à cinq tours. Un navigateur peut participer une fois par tour. Un identifiant de navigateur ne prouve pas l’identité d’une personne. Le seuil et le bruit ne suffisent pas à établir une garantie juridique ou de confidentialité différentielle pour un déploiement réel. Le serveur voit les mises à jour avant agrégation. Il faut une analyse dédiée des risques, de la composition et du protocole avant toute étude réelle.

La simulation se reproduit avec python scripts/simulate_fedavg.py. Le diagnostic offline se reproduit avec python scripts/monitor_reference.py. Le test en ligne exige des volontaires et un environnement accessible à leurs appareils. Aucun participant TN/TA ni résultat terrain n’est créé par ces scripts.

Redémarrer python app.py après une modification du code Python. Le site est disponible sur http://127.0.0.1:8001 et le tableau sur /admin. Le rapport PDF existant décrit une version antérieure et doit être actualisé avant le rendu.


### Organisation de l’interface

La démonstration OULAD et le formulaire de contribution fédérée sont accessibles depuis le tableau administrateur via « Ouvrir le laboratoire OULAD ». Les actions du laboratoire utilisent des clés locales distinctes de celles du profil étudiant. Les sections « Recommandé pour vous » et « Explorer les cours » restent sur l’accueil étudiant.


## Corrections récentes

L’inscription demande 3 à 5 cours. Un profil ancien hors de cette plage est invité à compléter ses choix. Les recommandations de cours combinent une popularité OULAD agrégée, les voisins intermodules dérivés des voisins d’items, les thèmes et les notes locales. Les correspondances entre modules et cours restent des associations de démonstration. Les voisins intermodules peuvent être rares.

La nouvelle évaluation scripts/evaluate_calendar.py applique une seule chronologie train/validation/test. Les débuts B et J sont approximés au 1er février et au 1er octobre. Les paires sont datées par leur dernier jour d’activité. Les poids sont choisis sur validation, puis les résultats sont calculés sur le test. Voir reports/generated/calendar_evaluation.json. Les résultats de `evaluation.json` sont un benchmark séparé, plus ancien, et ne doivent pas être mélangés à ceux du split train/validation/test.

Les routes GET /recommend/{user_id}, POST /feedback et DELETE /feedback/{user_id} sont facultatives. Le navigateur ne partage une note et un UUID aléatoire qu’après accord distinct. Le serveur conserve les préférences individuelles en mémoire jusqu’à une heure d’inactivité. Les comptages agrégés sont conservés jusqu’à 30 jours, avec purge à la prochaine réception. L’effacement retire les préférences en mémoire et laisse les comptages anonymisés. Le suivi compare les distributions de modules sur 7 jours à la référence OULAD après 20 retours. Il ne mesure pas la dérive de concept ni une représentativité TN/TA.

La borne ε affichée pour les tours fédérés est conditionnelle à des slots fixes, à une relation ajout/retrait et à un bruit gaussien indépendant sur la somme bornée. Elle concerne les paramètres agrégés publiés. Le serveur reçoit les mises à jour individuelles, le nombre de participants est visible et l’identité des personnes n’est pas vérifiée. Cette borne ne constitue pas une validation de confidentialité du système complet ni une validation juridique. Le protocole terrain, les résultats TN/TA et la conformité restent à faire valider par l’établissement.
