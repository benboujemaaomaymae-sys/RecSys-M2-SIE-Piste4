# EduRec — Rapport complet d’évolution et d’évaluation

**Master 2 — Systèmes Intelligents pour l’Éducation (M2 SIE)**  
**Établissement :** Université Moulay Ismaïl — École Normale Supérieure de Meknès  
**Module :** Technologie Blockchain et Systèmes de Recommandation  
**Élément :** Systèmes de Recommandation pour l’Éducation  
**Piste :** Piste 4 — vie privée par conception  
**Réalisé par :** Omayma Ben Boujemaa et Btisam Oujid  
**Encadrant :** Pr. Abdelaaziz Hessane  
**Année universitaire :** 2026–2027 · **Groupe :** 4  
**Version de travail :** 31 décembre 2026  

> Ce document rassemble l’évolution du projet jusqu’aux fichiers présents dans le dépôt à cette date. Les résultats d’un notebook, du benchmark OULAD et de l’étude en ligne sont séparés, car ils ne proviennent pas du même jeu de données ni du même protocole. Les chiffres issus du site étudiant sont des instantanés et changent avec les nouvelles participations, les événements ou les retraits.

## Résumé

EduRec est un prototype web qui recommande des ressources d’apprentissage à partir du jeu public OULAD. Le modèle public calcule des similarités entre ressources avec un filtrage collaboratif item-based. Les préférences et l’historique utilisés pour personnaliser les suggestions sont gardés dans le navigateur. Le classement combine le voisinage item-item, l’affinité avec le type de ressource et la popularité, puis applique un reranking MMR contrôlé par λ.

Le travail a suivi plusieurs étapes : compréhension du sujet et du gabarit, préparation des interactions OULAD, construction du moteur, évaluation hors ligne, exploration des hyperparamètres, réalisation des interfaces étudiant et administrateur, mise en place d’une étude A/B facultative TN/TA, puis séparation explicite des résultats en ligne, des expériences OULAD et de la simulation fédérée. Cinq notebooks couvrent les données et baselines, la simulation fédérée, l’ablation, la comparaison OULAD/terrain et l’entraînement du modèle.

Les tests ne désignent pas un unique « meilleur modèle » dans tous les contextes. Sur le holdout par apprenant du notebook d’entraînement, Item-CF a le meilleur nDCG@10 parmi quatre méthodes (0,7493 sur 584 profils). Dans une évaluation chronologique globale distincte, Item-CF atteint aussi le meilleur nDCG@10 (0,2542 sur 300 profils). Le benchmark complémentaire à trois graines donne toutefois la meilleure moyenne nDCG à la popularité (0,7066). Ces nombres ne sont pas contradictoires : les coupes temporelles, les candidats et les échantillons diffèrent. Pour K, le test descriptif favorise K=5 en nDCG, tandis que K=20 récupère davantage de cibles; K=10 reste un compromis et la valeur utilisée dans les tableaux @10.

Le sweep notebook de `TOP_NEIGHBORS` et λ préfère 8 voisins et λ=1 sur 30 profils de validation. Ce résultat est exploratoire : λ=1 supprime la pénalité de diversité du MMR et l’échantillon est petit. Le réglage de l’interface reste modifiable. Une courbe SVD montre un minimum de RMSE validation à 32 facteurs, suivi d’une légère remontée à 48; c’est un signal modéré de surajustement du SVD, pas un diagnostic du moteur Item-CF.

L’étude TN/TA attribue chaque inscription consentie au groupe A (popularité) ou B (hybride/MMR et signal terrain disponible). Les réponses en ligne ne réentraînent pas automatiquement les benchmarks OULAD. Le panneau d’administration distingue étude de terrain, benchmark hors ligne, simulation FedAvg et télémétrie technique. Les résultats terrain restent descriptifs et ne suffisent pas à établir un effet pédagogique ou causal.

## 1. Point de départ, demande et objectifs

### 1.1 Compréhension du sujet

Le travail a été orienté vers un prototype de recommandation éducative, l’évaluation de méthodes de classement et la protection des données des apprenants. La Piste 4 met l’accent sur la vie privée par conception. Les principes retenus sont donc : profil personnel côté navigateur, consentement explicite, collecte terrain facultative et minimisée, séparation des données publiques OULAD et des observations TN/TA, et présentation des limites des expériences.

Le rapport et l’interface doivent rendre lisibles quatre choses : quelle méthode recommande, quelles données la méthode utilise, comment les résultats ont été évalués, et ce qui peut ou ne peut pas être conclu à partir des chiffres.

### 1.2 Objectifs techniques

1. Préparer des interactions historiques publiques et reproductibles à partir d’OULAD.
2. Construire un moteur de recommandation capable de classer des ressources non vues.
3. Comparer des baselines et des variantes avec un protocole de séparation clair.
4. Explorer K, le nombre de voisins, λ et le rang SVD afin de justifier les valeurs.
5. Réaliser une interface étudiant, un parcours d’inscription et une page de surveillance.
6. Recueillir séparément des indicateurs TN/TA après consentement explicite.
7. Expliquer les notebooks et distinguer les mesures hors ligne des mesures en ligne.

### 1.3 Étendue et limites de la démonstration

EduRec est un prototype. Les identifiants et types OULAD sont affichés comme ressources de démonstration; les CSV ne donnent pas les titres pédagogiques ni les liens vers les contenus d’un LMS. Les associations entre les cours affichés dans la bibliothèque et les codes de modules OULAD sont des correspondances pédagogiques locales, pas des correspondances attestées par OULAD. Le prototype ne prouve pas une amélioration des apprentissages.

## 2. Parcours de réalisation

| Étape | Travail réalisé | Résultat / décision |
|---|---|---|
| 1. Cadrage | Lecture du sujet, du gabarit de rapport et du contexte de la Piste 4 | Recommandation éducative avec attention portée à la vie privée et à la reproductibilité |
| 2. Données | Inspection des tables OULAD, choix des journaux `studentVle.csv` et du catalogue `vle.csv` | Interactions implicites apprenant-ressource agrégées |
| 3. Préparation | Retrait des clics non positifs, agrégation, transformation logarithmique, pseudonymisation | Matrice creuse de travail sans noms ni caractéristiques démographiques |
| 4. Méthodes | Baselines Popularité, Item-CF, TF-IDF et SVD; combinaison hybride et MMR | Plusieurs méthodes mesurées sur des cibles comparables dans chaque protocole |
| 5. Validation | Split temporel, K=5/10/20, sweep des voisins et de λ, courbe SVD train/validation | Choix discutés avec les compromis et les limites d’échantillon |
| 6. Interface étudiant | Profil local, cohorte déclarée, choix de cours, recommandations, activités et retours | Personnalisation locale et consentements distincts |
| 7. Étude TN/TA | Consentement facultatif, inscription pseudonymisée, allocation A/B persistante et événements | Mesures de terrain séparées du benchmark public |
| 8. Administration | Tableau réorganisé autour de la source et du rôle de chaque mesure | Séparation de l’étude, de l’évaluation OULAD, de FedAvg et de la télémétrie |
| 9. Documentation | Explications des notebooks, du protocole, des tests et des limites | Rapport et fichiers de reproduction dans `reports/`, `docs/` et `notebooks/` |

## 3. Données OULAD et préparation

### 3.1 Source et dimensions

OULAD est un jeu historique public décrivant des cours, des ressources VLE et des traces d’activité d’apprenants. Les sources de travail du dépôt sont `data/studentVle.csv` et `data/vle.csv`. Les données sont des clics observés : un clic est un signal implicite d’exposition ou d’activité, pas une preuve de compréhension, d’utilité ou de satisfaction.

Les sorties des scripts et notebooks du dépôt indiquent environ **10,66 millions de lignes de journal brut**, ramenées à **1 960 496 paires apprenant-ressource agrégées**, **26 074 profils pseudonymisés** et **6 268 ressources actives**. Les évaluations chronologiques utilisent un sous-ensemble de **3 801 ressources candidates** présentes au train dans ce protocole précis.

### 3.2 Prétraitement

Le pipeline lit le journal par blocs, convertit les clics, garde les clics positifs, puis agrège les observations au niveau de la paire apprenant-ressource. Les clics sont transformés par `log(1 + clics)` afin de réduire le poids des répétitions très élevées. Les identifiants apprenant sont remplacés dans le jeu de travail par des clés pseudonymisées calculées avec un sel en mémoire. Le modèle exporté pour le navigateur ne contient pas de clé apprenant.

Les attributs démographiques de `studentInfo.csv` ne sont pas inclus dans les caractéristiques du moteur. La pseudonymisation n’est pas présentée comme une anonymisation garantie : elle réduit les identifiants directement lisibles dans le jeu de travail, mais il faut toujours contrôler l’accès et les usages.

### 3.3 Schéma de préparation

```mermaid
flowchart LR
    A[studentVle.csv<br/>clics] --> C[Nettoyage et filtrage]
    B[vle.csv<br/>métadonnées ressources] --> C
    C --> D[Agrégation apprenant × ressource]
    D --> E[log(1 + clics)]
    E --> F[Clé apprenant pseudonymisée]
    F --> G[Interactions de travail]
    G --> H[Train / validation / test]
    G --> I[Similarités publiques item-item]
    I --> J[Catalogue et voisins sans profils]
```

### 3.4 Artefacts produits

Les principaux fichiers sont `data/processed/interactions.csv`, `items.csv`, `ondevice_catalog.json`, `item_neighbors.json`, `feature_store.sqlite3` et `recommendation_settings.json`. Le catalogue courant contient 6 268 ressources. L’artefact `item_neighbors.json` présent dans le dépôt a 6 268 clés et exactement 8 voisins positifs par ressource (50 144 liens au total). La version embarquée est `oulad-item-cosine-v1`.

## 4. Méthodes de recommandation

### 4.1 Baselines et modèles comparés

| Méthode | Signal utilisé | Rôle dans le projet |
|---|---|---|
| Popularité | Nombre ou poids total d’interactions dans le train | Baseline simple et mode général sans profil personnalisé |
| Item-CF | Similarité cosinus entre vecteurs de ressources construits à partir des profils d’interaction | Baseline collaborative item-based et voisinage de l’application |
| TF-IDF contenu | Texte dérivé de métadonnées publiques, notamment module, type et présentation | Baseline de contenu, limitée par les métadonnées disponibles |
| SVD | Facteurs latents de la matrice creuse apprenant-ressource | Méthode comparée hors ligne, pas le moteur Item-CF de l’interface |
| Hybride | Popularité, Item-CF et affinité de type | Combine plusieurs signaux dans le mode personnalisé |
| Hybride + MMR | Hybride suivi d’un reclassement pertinence/diversité | Variante visant à limiter les listes répétitives |

Le terme **Item-CF** signifie filtrage collaboratif fondé sur les items/ressources. Il estime la proximité entre deux ressources à partir de profils qui ont interagi avec elles. Cela ne veut pas dire que deux étudiants ont le même intérêt exact : le moteur utilise des cooccurrences agrégées pour estimer une similarité, puis le navigateur applique ces voisins à l’historique local.

### 4.1.1 Régularisation L2 vue en cours : présence dans le code

La fonction de coût présentée en cours est une régularisation pour un modèle de factorisation qui apprend des vecteurs utilisateur `p_u` et item `q_i` :

```text
L = Σ(u,i)∈Ω (r_ui − p_uᵀ q_i)²
    + λ_L2 (||p_u||² + ||q_i||²)
```

**Cette pénalité L2 n’est pas implémentée explicitement dans le modèle principal actuel.** Le moteur livré calcule une similarité cosinus Item-CF entre ressources; il n’apprend pas ces facteurs utilisateur et item. La formule ne s’ajoute donc pas directement au calcul de cosine similarity.

Le notebook compare aussi une SVD de rang fixé avec `scipy.sparse.linalg.svds(..., k=32)`. Cette SVD tronquée n’optimise pas dans le code la fonction ci-dessus avec un coefficient `λ_L2`; elle fournit une approximation de rang faible. La simulation `fed_sim` écrête la norme du gradient par client avant d’ajouter éventuellement du bruit, mais cet **écrêtage L2** sert à borner une mise à jour dans l’expérience de confidentialité différentielle. Ce n’est pas la pénalité L2 de la fonction de coût.

Il existe donc deux paramètres qui portent une lettre similaire mais ont des rôles distincts : **`λ_L2`** pénaliserait la taille des facteurs pendant l’apprentissage d’une factorisation; **`λ_MMR`** règle après coup le compromis pertinence/diversité du classement. Le curseur admin et le `LAMBDA=0.72` des cellules de recommandation désignent `λ_MMR`, pas la régularisation L2.

Pour le modèle Item-CF actuel, il n’est pas nécessaire d’ajouter cette pénalité : elle ne correspond pas à son calcul. Si l’équipe veut présenter la régularisation du cours dans une expérience de factorisation, il faut ajouter un modèle distinct de factorisation régularisée, tester `λ_L2` sur la validation (avec plusieurs valeurs, idéalement espacées sur une échelle logarithmique), puis comparer ce modèle à la SVD actuelle sur le même split. Le test final reste réservé à la confirmation; aucune valeur de `λ_L2` ne peut être annoncée comme « meilleure » avant ce sweep.

### 4.2 Calcul des voisins Item-CF

Le code construit une matrice apprenant-ressource creuse. Il applique `log(1 + clics)`, transpose la matrice afin de représenter chaque ressource par ses apprenants, normalise les vecteurs et calcule la similarité cosinus entre les ressources. Seuls les voisins positifs les plus proches sont exportés. Dans le navigateur, les ressources déjà vues ou masquées sont retirées des candidates.

### 4.3 Score hybride et MMR

Dans le notebook d’entraînement, le score de pertinence est calculé à partir de trois composantes normalisées :

```text
score = 0,66 × Item-CF + 0,22 × affinité de type + 0,12 × popularité
MMR   = λ × pertinence − (1 − λ) × similarité redondante
```

Quand λ est élevé, le classement conserve plus fortement la pertinence initiale. Quand λ est faible, le coût de répétition pèse davantage et les recommandations sont plus diversifiées. À λ=1, la pénalité de redondance est nulle. Le réglage de l’interface est sauvegardé dans `data/processed/recommendation_settings.json`.

### 4.4 Switching dans le parcours étudiant

Le mode sans historique personnalisé s’appuie sur la popularité et les choix d’initialisation. Après consentement au profil local et utilisation du parcours, les suggestions personnalisées peuvent mobiliser l’historique local et les signaux hybrides. Le profil et l’historique de recommandation restent dans le navigateur. Dans l’étude A/B, A désigne la popularité et B le classement hybride testé; l’attribution est faite à l’inscription et reste stable pour cette participation.

### 4.5 Top-K

K est le nombre de recommandations retournées. K n’est pas une méthode d’apprentissage; il change la longueur de la liste et donc la façon dont Precision, Recall et nDCG sont calculés. L’évaluation du projet rapporte souvent @10 afin de garder un indicateur commun. Le notebook teste aussi K=5 et K=20 pour rendre le compromis visible.

## 5. Organisation des notebooks

| Notebook | Question traitée | Sortie ou usage principal |
|---|---|---|
| `notebooks/01_eda_baselines.ipynb` | Quelles sont les dimensions et distributions des interactions OULAD? Comment les baselines se comportent-elles? | EDA et synthèse de méthodes de référence |
| `notebooks/02_federated_hybrid.ipynb` | Que donne une simulation de factorisation fédérée avec écrêtage et bruit? | Mise à jour FedAvg pédagogique; 64 clients simulés dans le notebook et borne conditionnelle ε |
| `notebooks/03_evaluation_ablation.ipynb` | Quels signaux portent l’hybride et comment les résultats changent-ils sur plusieurs graines? | Comparaison multi-seeds et ablation popularité/CF/contenu |
| `notebooks/04_comparaison_oulad_terrain.ipynb` | Comment lire côte à côte le benchmark public et le résumé TN/TA? | Résultats OULAD conservés et résumé agrégé récupéré de l’API à l’exécution |
| `notebooks/entrainement_modele.ipynb` | Comment préparer, comparer, régler et exporter le modèle? | Split, Item-CF, Popularité/SVD/Hybride, K, sweep de voisins/λ, courbe SVD, export |

Le notebook 04 ne transforme pas les événements TN/TA en données OULAD et ne recalcule pas le benchmark à chaque interaction. Il affiche deux sources séparées. Le notebook d’entraînement effectue le calcul OULAD hors ligne; il ne peut pas automatiquement voir la base distante du site étudiant.

## 6. Protocoles d’évaluation

### 6.1 Mesures

| Mesure | Lecture |
|---|---|
| Precision@K | Part des K places de la liste correspondant à une cible pertinente |
| Recall@K | Part des ressources cibles retrouvées dans les K premières |
| nDCG@K | Qualité du classement, avec plus de poids aux bonnes ressources placées tôt |
| Hit Rate@K | Part des profils ayant au moins une cible dans la liste |
| MRR@K | Inverse du rang de la première cible pertinente |
| Coverage | Fraction du catalogue candidat exposée au moins une fois |
| ILD | Diversité intra-liste, ici principalement fondée sur le type d’activité |
| Nouveauté | Auto-information moyenne des recommandations par rapport à la popularité |
| RMSE | Erreur quadratique moyenne sur la valeur transformée des clics pour le diagnostic SVD |
| p Welch | Probabilité sous l’hypothèse nulle d’une différence moyenne compatible avec l’échantillon; ce n’est pas la probabilité que l’hypothèse nulle soit vraie |

Les résultats de clics mesurent la capacité à retrouver des interactions futures ou retenues dans OULAD, pas la réussite scolaire. Les p-values de l’étude TN/TA comparent des réponses entre petits groupes; elles n’enlèvent pas le biais d’auto-sélection, les différences de cohorte, les abandons ou les limites de l’allocation.

### 6.2 Deux protocoles OULAD à ne pas fusionner

**Protocole chronologique commun** (`scripts/evaluate_calendar.py`) : les dates de départ B/J sont approximées, les périodes sont séparées avant le 1er mars 2014, pendant mars et à partir du 1er avril. Les poids sont choisis sur une validation de 100 profils, puis les méthodes sont comparées sur 300 profils test. Le fichier généré indique 815 580 paires train, 103 860 validation et 1 041 056 test; 3 801 candidats communs. Ce protocole rend l’ordre temporel global visible, mais les dates de départ B/J restent approximatives.

**Protocole par apprenant du notebook** : les interactions les plus récentes de chaque apprenant sont réservées à l’évaluation. Les méthodes du tableau utilisent les mêmes 584 profils, mêmes candidates et mêmes cibles. C’est une comparaison interne équitable, mais ce n’est pas le split chronologique commun précédent.

**Benchmark complémentaire** (`reports/generated/evaluation.json`) : seuil global au 80e percentile de `last_day` par module-présentation, 600 profils et mesures de diversité. C’est encore un protocole distinct. Ses scores ne doivent pas être mélangés aux deux premiers tableaux.

## 7. Résultats et essais de valeur

### 7.1 Comparaison sur le split chronologique commun

Le jeu de validation a comparé les poids popularité/CF/contenu `(0,50; 0,35; 0,15)`, `(0,70; 0,20; 0,10)` et `(0,80; 0,10; 0,10)`. La première combinaison a gagné la validation nDCG du protocole (`0,083693`, contre `0,020094` et `0,011580`). MMR est ensuite évalué à λ=0,72.

| Méthode | Precision@10 | Recall@10 | nDCG@10 | Hit Rate@10 | MRR@10 | Coverage |
|---|---:|---:|---:|---:|---:|---:|
| Popularité | 0,0143 | 0,0035 | 0,0171 | 0,0833 | 0,0453 | 0,0061 |
| Item-CF | **0,2483** | **0,1037** | **0,2542** | **0,7400** | 0,4010 | **0,1497** |
| TF-IDF contenu | 0,1537 | 0,0636 | 0,1575 | 0,5367 | 0,2705 | 0,1281 |
| Hybride pondéré | 0,1917 | 0,0644 | 0,2160 | 0,6533 | **0,4067** | 0,0976 |
| Hybride + MMR | 0,1167 | 0,0368 | 0,1458 | 0,5533 | 0,3639 | 0,0776 |

**Lecture :** Item-CF est le meilleur en nDCG@10 et couverture sur ce protocole. L’hybride pondéré a un MRR légèrement supérieur à Item-CF, mais une précision, un rappel et un nDCG plus faibles. Le MMR réduit la répétition selon l’objectif de diversité, mais ici il abaisse les mesures de pertinence; il ne faut donc pas prétendre qu’il améliore toutes les dimensions. Les faibles scores absolus du tableau reflètent aussi le cadre des candidats et la séparation temporelle.

### 7.2 Comparaison des quatre méthodes dans le notebook

Résultat courant enregistré dans `entrainement_modele.ipynb` : 584 profils test, mêmes cibles et candidates, K=10. SVD utilise 32 facteurs dans cette comparaison.

| Méthode | Precision@10 | Recall@10 | nDCG@10 | Hit Rate@10 | MRR@10 |
|---|---:|---:|---:|---:|---:|
| Popularité | 0,5851 | 0,4635 | 0,7249 | 0,9538 | 0,9387 |
| **Item-CF** | **0,6074** | **0,4975** | **0,7493** | **0,9640** | 0,9268 |
| SVD | 0,6024 | 0,4789 | 0,7344 | 0,9538 | 0,9346 |
| Hybride + MMR | 0,5216 | 0,3948 | 0,5979 | 0,9332 | 0,7994 |

Sur ce holdout, Item-CF obtient le meilleur nDCG et rappel. La popularité obtient le meilleur MRR, donc sa première cible pertinente est souvent bien placée même si sa couverture de toutes les cibles est moins forte. Cette table ne prouve pas une supériorité statistique : elle donne les moyennes d’un split, sans intervalle de confiance ni test apparié entre méthodes.

### 7.3 Test K=5, 10 et 20

Le tableau résume nDCG pour les quatre méthodes. K=5 donne le score nDCG maximal de ce tableau; K=20 augmente le nombre de possibilités de retrouver les cibles, mais chaque liste est plus longue.

| K | Popularité nDCG | Item-CF nDCG | SVD nDCG | Hybride + MMR nDCG |
|---:|---:|---:|---:|---:|
| 5 | 0,7887 | **0,7979** | 0,7856 | **0,6035** |
| 10 | 0,7249 | 0,7493 | 0,7344 | 0,5979 |
| 20 | 0,7217 | 0,7483 | 0,7321 | 0,6002 |

Pour Item-CF, la précision passe de 0,7336 à K=5 à 0,6074 à K=10 et 0,4565 à K=20. Le rappel augmente en sens inverse : 0,3382, 0,4975, puis 0,6728. K=5 convient si l’on privilégie une petite liste très précise; K=20 si l’on cherche plus de rappel; K=10 est un compromis de présentation et le format @10 retenu dans plusieurs tableaux du projet. Ces valeurs viennent d’un seul holdout descriptif. Pour une sélection scientifique, il faudrait arrêter K avec une validation séparée puis confirmer le résultat sur un test réservé.

![Compromis Item-CF selon K](figures/compromis_k_item_cf.png)

### 7.4 Sweep de TOP_NEIGHBORS et de λ

Le notebook teste les neuf couples du produit `TOP_NEIGHBORS ∈ {8, 24, 48}` et `λ ∈ {0; 0,72; 1}`. Le classement est choisi d’après nDCG@10 sur 30 profils de validation; les profils restants (554 dans l’exécution enregistrée) servent de contrôle.

| Voisins | λ=0 | λ=0,72 | λ=1 |
|---:|---:|---:|---:|
| 8 | 0,1768 | 0,5458 | **0,6878** |
| 24 | 0,1509 | 0,5557 | 0,6828 |
| 48 | 0,1181 | 0,5888 | 0,6113 |

**Choix du sweep : 8 voisins, λ=1.** Le contrôle final enregistré est `n=554`, nDCG@10=`0,7163`. La validation moyenne est `0,6878`, donc le score du groupe réservé est plus élevé dans cette exécution; on n’observe pas un écart validation-test typique d’un surajustement à ce split. Mais la validation est seulement de 30 personnes et la variabilité est importante. Ce résultat doit rester un candidat à re-tester, pas une garantie de généralisation.

Le choix λ=1 privilégie intégralement le score de pertinence dans la formule MMR et annule le terme de diversité. Il est donc contradictoire de le présenter comme « meilleur » si l’objectif prioritaire est de diversifier. Le réglage final dépend du critère à défendre : pertinence, diversité, ou compromis. TOP_NEIGHBORS est le nombre de voisins examinés par ressource d’historique, pas le nombre de recommandations retournées.

![Résultat du sweep des voisins et de λ](figures/sweep_voisins_lambda.png)

Le contrôle du budget d’évaluation `MAX_USERS` sur les 30 profils a donné :

| Profils évalués | nDCG@10 moyen | Écart-type |
|---:|---:|---:|
| 10 | 0,6077 | 0,3316 |
| 20 | 0,6268 | 0,3051 |
| 30 | 0,6878 | 0,2698 |

La moyenne bouge et l’écart-type reste élevé : dix ou vingt personnes donnent des estimations instables. `MAX_USERS=600` dans les scripts borne la charge d’évaluation; ce n’est ni un poids appris ni une propriété algorithmique. L’exécution notebook n’a que 584 profils de test éligibles, donc elle ne peut pas en évaluer 600.

### 7.5 Courbe Training/Validation du SVD et surajustement

Le graphique demandé dans le notebook compare le RMSE train et validation selon le nombre de facteurs latents. Il porte sur la SVD. Item-CF ne s’entraîne pas par epochs; cette courbe ne diagnostique donc pas le moteur Item-CF.

| Facteurs SVD | RMSE Training | RMSE Validation |
|---:|---:|---:|
| 8 | 1,4643 | 2,0455 |
| 16 | 1,1151 | 1,7791 |
| 24 | 0,9049 | 1,6964 |
| **32** | **0,8566** | **1,6746** |
| 48 | **0,8085** | 1,6856 |

À 48 facteurs, l’erreur train continue de baisser tandis que la validation remonte de 1,6746 à 1,6856. C’est un **signal léger** de surajustement après 32 facteurs dans cette expérience. Le meilleur point de validation affiché est 32. La différence est petite et les RMSE sont calculés sur des échantillons/protocoles définis dans le notebook; il faudrait répéter avec plusieurs graines et évaluer sur un test séparé pour conclure plus fermement. La SVD est une comparaison hors ligne et n’est pas le modèle item-item exporté pour le site.

![Courbes Training et Validation de la SVD](figures/courbe_svd_train_validation.png)

### 7.6 Comparaison complémentaire sur trois graines

Le fichier `reports/generated/extended_experiments.json` agrège trois graines avec environ 197 à 200 profils retenus par graine. Il utilise un autre protocole OULAD au seuil 80e percentile par module-présentation. nDCG moyen ± écart-type :

| Méthode | nDCG@10 moyen ± écart-type |
|---|---:|
| Popularité | **0,70661 ± 0,01816** |
| SVD | 0,65326 ± 0,01605 |
| Hybride | 0,58460 ± 0,01884 |
| Hybride + MMR | 0,57529 ± 0,01992 |
| Item-CF | 0,33593 ± 0,00695 |

Cette expérience classe la popularité en tête, contrairement aux deux comparaisons précédentes. Ce n’est pas une raison de fusionner ou de choisir opportunément des lignes : les protocoles, échantillons, candidats et pondérations diffèrent. La conclusion sérieuse est que le classement des méthodes dépend du split et qu’un protocole cible unique doit être annoncé avant l’évaluation finale. Les écarts-types sur trois graines montrent la variation observée entre ces exécutions, pas un intervalle de confiance complet pour toutes les populations.

### 7.7 Résultats complémentaires de diversité

Dans `evaluation.json` (600 profils, autre split), la popularité atteint nDCG=0,71354, coverage=0,17071, ILD=0,75404 et nouveauté=10,644 bits. L’hybride + MMR atteint nDCG=0,31965, coverage=0,33248, ILD=0,50270 et nouveauté=12,465 bits. Dans ce fichier, la variante expérimentale à forte pondération de popularité sans MMR atteint nDCG=0,66336. Cette expérience illustre un compromis : l’hybride + MMR élargit le catalogue exposé et augmente la nouveauté, mais ses indicateurs de pertinence sont inférieurs à la popularité. Une exposition minimale de type de 0 indique qu’au moins un type n’est pas exposé; ce n’est pas une mesure de parité entre cohortes TN/TA.

### 7.8 Simulation FedAvg

FedAvg est une expérience distincte sur OULAD, exécutée localement. `fedavg_round.json` enregistre 8 clients simulés, 2 400 profils échantillonnés, 5 tours, 139 567 exemples train et 36 648 exemples retenus. L’exactitude FedAvg sans bruit reportée est 0,47241 contre 0,23215 pour la baseline majoritaire. La variante avec bruit gaussien donne 0,37246. Le notebook de simulation indique aussi une borne théorique conditionnelle ε≈6,003 pour δ=10⁻⁵, sous ses hypothèses. Cette simulation n’est pas une collecte faite sur les appareils TN/TA et FedAvg seul ne prouve pas une confidentialité différentielle du système complet.

## 8. Étude en ligne TN/TA

### 8.1 Bras A et B

| Bras | Méthode | Utilité expérimentale |
|---|---|---|
| A | Popularité OULAD | Groupe de référence simple |
| B | Classement hybride, MMR et signal terrain lorsqu’il est publié | Méthode testée |

Les participants sont affectés aléatoirement à l’inscription. Leur affectation est conservée pour cette participation afin qu’une même participation ne change pas de méthode en cours de parcours. A et B ne signifient pas TN et TA : la cohorte déclarée (TN/TA) est une autre variable. A/B compare les méthodes; TN/TA décrit la cohorte déclarée. Cette allocation n’est pas stratifiée, donc de petits groupes peuvent être déséquilibrés.

### 8.2 Consentement, mesures et retrait

Le formulaire d’inscription présente le profil local et, séparément, l’accord facultatif pour l’étude. L’étude n’est pas requise pour utiliser le site. Les événements implémentés sont exposition, ouverture, complétion, score de quiz et satisfaction; les scores sont bornés entre 0 et 1. Le nom affiché et les commentaires libres ne sont pas envoyés au service terrain. Une personne peut retirer l’étude; la suppression du participant cascade sur ses événements et invalide le modèle terrain afin de déclencher un nouveau calcul.

Sur une page d’inscription, la case facultative est décochée au départ. Si elle est sélectionnée, l’inscription à l’étude se fait avec le consentement joint à la soumission. Un profil déjà créé peut rejoindre l’étude séparément depuis la page étudiant. Cette logique évite de confondre l’accord de stockage local du profil et l’accord d’envoi de données terrain.

### 8.3 Comment les compteurs sont calculés

La table `events` utilise la clé primaire `(participant, kind, module)`. Par conséquent, le compteur d’interactions de ce service compte des **combinaisons distinctes** participant/type/module; un nouvel envoi de la même combinaison met à jour la ligne plutôt que d’en ajouter une autre. Ce compteur n’est pas un nombre brut de clics répétés. La table `participants` contient l’identifiant aléatoire, la cohorte déclarée, le bras, la version de consentement et la date d’inscription. Ces données sont conservées dans SQLite côté serveur.

Une participation correspond à un identifiant navigateur/pseudonyme d’inscription, pas à une identité universitaire vérifiée. Deux navigateurs ou appareils peuvent créer deux inscriptions; deux personnes partageant un même contexte de navigateur peuvent aussi poser une difficulté d’interprétation. Les résultats ne permettent donc pas d’affirmer qu’un CNE est compté une seule fois.

### 8.4 ETL terrain et état de publication

Le serveur tente l’ETL au démarrage puis toutes les 60 secondes; le bouton administrateur permet aussi de déclencher un recalcul. Le pipeline attend au moins 20 participations, 150 événements distincts et au moins 10 lignes de scores quiz/satisfaction. Pour publier un signal par module, la logique de l’ETL exige aussi au moins cinq participants pour ce module. Il construit un prior moyen et des moyennes de module lissées, puis calcule une erreur absolue sur une tranche de validation des observations étiquetées.

Le bouton **Recalculer le modèle terrain (ETL)** relit les événements déjà enregistrés et met à jour l’état/modèle s’il y a assez de données; il ne vide pas la base et ne supprime pas les anciennes participations. Un retrait est une opération séparée : il efface la participation et ses événements associés, puis marque le modèle à recalculer.

L’indicateur **MAE** n’est pas une mesure de la précision des recommandations ni de la réussite éducative. Il correspond à l’erreur absolue de validation de ce petit agrégat de scores, pour les observations évaluables. Une valeur comme 0,267 observée dans un ancien instantané ne peut pas être qualifiée de « bonne » ou « mauvaise » sans baseline, taille de test et intervalle d’incertitude. Après un retrait, l’état « À recalculer après retrait » est attendu : les anciens compteurs peuvent rester visibles alors que le modèle a été invalidé.

### 8.5 Instantanés en ligne et incertitude

Un instantané enregistré dans le notebook 04 à `2026-12-30T18:51:41+01:00` indiquait **25 participations**, **238 événements distincts**, **15 TN**, **10 TA**, ETL « À recalculer après retrait » et modèle non publié. Un autre état du dashboard/rapport de revue, relevé à un moment distinct, indiquait 25 participations et 239 événements, avec 14 en A et 11 en B; des captures ultérieures montraient des compteurs plus élevés. Ces différences sont normales pour un service vivant et montrent pourquoi chaque chiffre doit être daté et rechargé avant le rendu final.

Un instantané historique déjà consigné dans le rapport précédent donnait : complétion A 69,4 % (n=12) / B 75,0 % (n=9), quiz A 63,9 % (n=6) / B 61,1 % (n=6), satisfaction A 74,1 % (n=9) / B 67,4 % (n=9). Les p-values de Welch correspondantes étaient 0,775, 0,857 et 0,597. Elles sont supérieures à 0,05; ces résultats ne permettent pas de rejeter l’hypothèse nulle dans ces tests. Ils ne prouvent pas que A et B sont égaux ni qu’aucun effet n’existe : les échantillons sont petits et les mesures exploratoires. Avant soumission, il faut reprendre les nombres dans le dashboard en ligne et indiquer une date précise.

## 9. Interfaces et évolution du parcours

### 9.1 Inscription et espace étudiant

La page d’entrée permet de créer un profil local avec nom affiché, cohorte déclarée TN/TA et trois à cinq cours. Le consentement au profil local est obligatoire pour la personnalisation locale. Le consentement à l’étude terrain est distinct et facultatif. L’accord d’étude a été déplacé dans le bloc de confidentialité de l’inscription pour rendre le choix visible au moment où l’étudiant crée son profil. Le profil local peut être effacé depuis l’espace étudiant.

L’espace étudiant regroupe le message d’accueil, les suggestions, le catalogue, la bibliothèque de démonstration et les activités/quiz. Les marques de progression, préférences et une partie des retours restent dans le stockage local du navigateur. L’étude terrain transmet uniquement les événements de son schéma après participation.

![Parcours étudiant](figures/interface-etudiante.png)

### 9.2 Tableau administrateur réorganisé

La page administrateur a été restructurée afin que les sections répondent chacune à une question différente :

1. **Étude terrain TN/TA** : participations, événements distincts, cohortes, bras A/B, complétion, quiz, satisfaction et état ETL.
2. **Catalogue de démonstration** : correspondances entre intitulés EduRec et codes OULAD, présentées comme associations locales.
3. **Évaluation chronologique** : métriques calculées hors ligne sur OULAD et chargées depuis un JSON de rapport.
4. **Configuration MMR** : valeur λ et sélection du modèle fédéré de démonstration; réglage persistant dans un fichier local.
5. **Expériences OULAD / FedAvg** : simulation distincte, métriques de référence et compteurs de tours.
6. **Benchmark offline et diversité** : Popularité, Item-CF, TF-IDF, hybride, coverage, ILD et nouveauté.
7. **Télémétrie technique** : compteurs agrégés facultatifs sans identifiant ni ressource.
8. **Suivi technique** : état de l’API, du catalogue, de la dérive et du terrain.

Le libellé de source rappelle que les interactions TN/TA peuvent alimenter le signal terrain du bras B après publication du modèle, mais ne réécrivent pas les tableaux OULAD hors ligne. Le tableau de l’étude en ligne est chargé depuis `https://omaymaben.pythonanywhere.com/api/admin/study`; les métriques offline viennent de fichiers du dépôt. Si le code local change, il faut aussi déployer les fichiers concernés sur l’hébergement pour que le site public affiche la nouvelle interface.

![Tableau administrateur](figures/tableau-administrateur.png)

### 9.3 Local vs hébergé

La base locale `data/processed/field_study.sqlite3` et la base du serveur hébergé sont indépendantes. Une interaction envoyée à une instance locale écrit dans sa base locale; elle n’apparaît pas automatiquement sur l’hébergement. Le dashboard a été ajusté pour lire l’API d’étude hébergée afin de montrer les participations en ligne même lorsque le tableau est ouvert depuis localhost. Les changements UI/API ne sont visibles sur le site public qu’après déploiement.

### 9.4 Séparation logique des panneaux

| Panneau administratif | Source | Les interactions TN/TA le modifient-elles directement? |
|---|---|---|
| Étude terrain A/B | Base terrain du service indiqué | Oui, après envoi/agrégation et actualisation |
| Évaluation chronologique | JSON de résultats OULAD produit hors ligne | Non; il faut relancer l’évaluation OULAD |
| Configuration du classement | Paramètre λ et choix de configuration | Le réglage modifie les classements concernés, pas les résultats de benchmark déjà écrits |
| Expériences FedAvg | Résultats/état de simulation OULAD | Non; c’est une expérience séparée |
| Benchmark offline OULAD | `reports/generated/evaluation.json` | Non |
| Diversité/couverture | Résultats offline des listes recommandées | Non |
| Télémétrie | Compteurs techniques agrégés facultatifs | Seulement si cette télémétrie est acceptée et envoyée; ce n’est pas le journal d’étude |

### 9.5 Schéma d’architecture

```mermaid
flowchart TB
    subgraph Data[Préparation hors ligne]
        O[CSV publics OULAD] --> P[Prétraitement et pseudonymisation]
        P --> M[Similarités item-item et catalogue]
        P --> E[Benchmarks et notebooks]
    end
    subgraph Browser[Navigateur étudiant]
        U[Profil local et historique] --> R[Classement et MMR]
        M --> R
        R --> UI[Suggestions et activités]
    end
    subgraph Server[API FastAPI et SQLite]
        C[Consentement étude] --> S[Événements pseudonymisés TN/TA]
        S --> T[Résumé A/B et ETL terrain]
        T --> B[Signal terrain facultatif pour B]
        A[Opt-in télémétrie] --> Q[Compteurs techniques agrégés]
    end
    R -. uniquement si participation étude .-> S
    B -. signal publié .-> R
    E --> Admin[Administration : sources séparées]
    T --> Admin
    Q --> Admin
```

### 9.6 Flux étudiant et étude

```mermaid
sequenceDiagram
    participant E as Étudiant
    participant N as Navigateur EduRec
    participant API as API terrain
    participant DB as SQLite terrain
    E->>N: Crée un profil local et choisit ses cours
    opt Accord distinct à l’étude
        E->>N: Coche la participation
        N->>API: Inscription avec cohorte et consentement
        API->>DB: Identifiant aléatoire + cohorte + bras A/B
        API-->>N: ID et bras attribué
    end
    N->>N: Classe les ressources localement
    opt Participation active
        N->>API: Exposition / ouverture / complétion / score
        API->>DB: Upsert par participant, type, module
    end
    API->>DB: ETL périodique ou déclenché par admin
    API-->>N: Signal terrain B si seuils et effectifs suffisants
```

## 10. APIs, stockage et notebooks de simulation

### 10.1 APIs principales

| Route | Fonction |
|---|---|
| `GET /api/catalog` | Catalogue public de ressources OULAD |
| `GET /api/model` | Voisins item-item exportés |
| `GET /api/ranking/settings` / `POST` | Lire/sauvegarder λ et préférence FedAvg locale |
| `POST /api/study/enroll` | Créer une participation consentie et attribuer A/B |
| `POST /api/study/event` | Ajouter ou mettre à jour l’événement terrain conforme au schéma |
| `DELETE /api/study/{participant_id}` | Retrait et suppression des événements associés |
| `GET /api/study/model` | Récupérer le signal terrain publié ou nul |
| `GET /api/admin/study` | Résumé agrégé de l’étude pour l’administration |
| `POST /api/admin/study/etl` | Déclencher l’ETL terrain |
| `POST /api/telemetry` | Enregistrer un type technique agrégé et une latence éventuelle |
| `GET /api/admin/metrics` | Agrégats et états de l’instance locale |

`/api/telemetry` accepte un schéma limité : type d’événement, latence facultative et jour de réception. Elle ne reçoit pas d’identifiant utilisateur, d’identifiant de ressource ou de texte libre. L’étude TN/TA est une API distincte parce qu’elle doit calculer des réponses par participation consentie.

### 10.2 Ce que FedAvg signifie ici

Le notebook 02 et le script de simulation répartissent artificiellement des historiques OULAD en clients simulés et agrègent des paramètres par FedAvg. Ce sont des calculs locaux sur une machine, pas des entraînements reçus des téléphones des étudiants. La variante bruitée et la borne ε sont des expériences pédagogiques sous hypothèses définies; le serveur de démonstration n’implémente pas automatiquement toutes les garanties requises pour une confidentialité différentielle de bout en bout.

## 11. Choix de paramètres et cohérence entre scripts

| Paramètre | Valeurs examinées / valeur observée | Sens | Décision à documenter |
|---|---|---|---|
| K | 5, 10, 20; benchmark de présentation @10 | Longueur de liste | Garder @10 comme format central du rapport; expliquer le compromis avec K=5/20 |
| `TOP_NEIGHBORS` | 8, 24, 48; sweep notebook gagnant 8 | Nombre de voisins item-item utilisés par ressource vue | Le fichier courant contient 8 voisins par ressource |
| λ MMR | 0, 0,72, 1; le sweep validation choisit 1 | Compromis pertinence / pénalité de redondance | λ=1 annule la diversité; conserver une valeur de compromis si la diversité est un objectif |
| `MAX_USERS` | 600 dans `scripts/evaluate.py`; notebook limité à 584 profils éligibles | Budget maximum d’évaluation | Paramètre de calcul/échantillonnage, pas un réglage du modèle |
| Rang SVD | 8, 16, 24, 32, 48; minimum validation à 32 | Complexité de la factorisation latente | 32 est le meilleur point de la courbe enregistrée; SVD reste hors du moteur Item-CF |

**Point de cohérence trouvé dans le dépôt :** le sweep du notebook met ensuite sa variable `TOP_NEIGHBORS` au choix 8 et l’export actuel contient 8 voisins par item. `scripts/build_ondevice_model.py` définit cependant `TOP_N=24`. Si le modèle est reconstruit par ce script, la taille des voisinages changera. Le rapport ne traite donc pas 8 et 24 comme une configuration déjà harmonisée. Il faut choisir une seule source de vérité pour le rebuild et vérifier l’artefact après réentraînement.

Le λ de sauvegarde local est actuellement `0,67` dans `recommendation_settings.json`; le champ par défaut du modèle API est `0,72` et les notebooks peuvent afficher leurs valeurs de leur propre exécution. Les réglages peuvent diverger entre dépôt local, notebook, JSON et site hébergé. Avant une présentation, noter la valeur effectivement chargée par l’instance montrée et ne pas citer une valeur par défaut comme si elle était partout appliquée.

## 12. Ce que l’on peut conclure

1. Le prototype complet combine données publiques OULAD, recommandations côté navigateur, étude TN/TA facultative et tableau de bord.
2. La popularité, Item-CF, SVD, l’hybride et MMR ont été comparés, mais le classement dépend du protocole d’évaluation.
3. K=5 améliore le nDCG dans le holdout du notebook, K=20 améliore le rappel; K=10 est conservé comme compromis et format standard @10.
4. Le sweep préférait 8 voisins et λ=1 sur 30 profils. Ce réglage est exploratoire et λ=1 ne produit pas de diversité MMR.
5. La courbe SVD suggère un léger surajustement à 48 facteurs et un minimum validation à 32; elle ne concerne pas Item-CF.
6. Les A/B TN/TA sont exploratoires. Des p-values >0,05 ne prouvent ni égalité ni absence d’effet.
7. Les compteurs terrain, le benchmark OULAD, la simulation FedAvg et la télémétrie sont des sources différentes; seuls les panneaux explicitement liés à chaque source doivent changer avec cette source.

## 13. Étapes à faire avant le rendu final

1. Harmoniser `TOP_N` entre le notebook et le script de construction, relancer le build retenu, puis consigner la version et le nombre de voisins exportés.
2. Choisir le critère principal de sélection (nDCG, précision, rappel, diversité ou compromis), fixer le protocole, utiliser validation pour choisir, et garder test pour la confirmation finale.
3. Rejouer le sweep des voisins et λ sur plusieurs graines ou folds, puis rapporter moyenne, variabilité et métriques de diversité en plus du nDCG.
4. Actualiser les chiffres A/B directement depuis l’API hébergée à une date annoncée; vérifier le statut ETL, le modèle publié, les n par mesure, t/p de Welch et Cohen d.
5. Déployer sur PythonAnywhere les modifications d’interface/API qui doivent être visibles en ligne; localhost et hébergement ont des bases différentes.
6. Documenter avec l’encadrant/établissement le consentement, la finalité, les personnes autorisées, la durée de conservation et la procédure de retrait.
7. Le PDF de 15 pages a été généré à partir de cette version; après toute modification du Markdown, le régénérer et contrôler de nouveau son rendu page par page.

## Conclusion

EduRec a évolué d’un moteur offline sur OULAD vers un prototype étudiant avec personnalisation locale et étude terrain A/B facultative. Les travaux incluent la préparation des données, Item-CF, les comparaisons avec Popularité/SVD/hybride, des essais de K et d’hyperparamètres, un graphique Training/Validation, plusieurs notebooks, l’ETL de terrain, des APIs et une page administrateur organisée par source.

Les expériences donnent des résultats utiles pour expliquer les choix, mais elles ne doivent pas être réunies en un seul classement artificiel : les protocoles ne sont pas identiques et les données de terrain ne sont pas le jeu OULAD. À ce stade, l’argument le plus défendable est de présenter un prototype fonctionnel, des comparaisons reproductibles et des limites explicites, puis d’harmoniser les paramètres de reconstruction et d’actualiser l’instantané en ligne avant le dépôt final.

## Références et fichiers de reproduction

- Kuzilek, J., Hlosta, M. & Zdrahal, Z. (2017). *OULAD: Open University Learning Analytics Dataset*. Figshare, DOI `10.6084/m9.figshare.5081998.v1`.
- `README.md` — installation, architecture et commandes de reproduction.
- `docs/protocole_terrain.md` — préparation et interprétation de l’étude TN/TA.
- `notebooks/entrainement_modele.ipynb` — comparaison des méthodes, K, voisins/λ, SVD et export.
- `notebooks/01_eda_baselines.ipynb`, `02_federated_hybrid.ipynb`, `03_evaluation_ablation.ipynb`, `04_comparaison_oulad_terrain.ipynb`.
- `scripts/evaluate_calendar.py` et `reports/generated/calendar_evaluation.json` — protocole chronologique commun.
- `scripts/evaluate.py` et `reports/generated/evaluation.json` — benchmark complémentaire et diversité.
- `reports/generated/extended_experiments.json` — trois graines, ablation et simulation DP.
- `reports/generated/fedavg_round.json` — résumé de la simulation FedAvg.
- `src/field_study.py`, `app.py`, `static/study-admin.js` — logique d’étude, APIs et dashboard.

