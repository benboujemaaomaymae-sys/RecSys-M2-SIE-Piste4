# Audit d’avancement EduRec

Revue du dépôt et du site hébergé le 30 décembre 2026. Les compteurs du site sont vivants et peuvent changer.

## Éléments présents

- Cinq notebooks Jupyter sont présents. Le notebook d’entraînement vient d’être complété avec une comparaison exécutée Popularité / Item-CF / SVD / Hybride + MMR sur le même holdout par apprenant.
- Sur 585 profils test, le meilleur nDCG@10 est Item-CF (0,7764), puis SVD (0,7534), Popularité (0,7456) et Hybride + MMR (0,6122). Ce split complémentaire n’est pas le split chronologique global du benchmark principal.
- Le notebook compare maintenant K=5, 10 et 20. K=5 a le nDCG le plus élevé; K=20 augmente le Recall mais baisse la Precision. L’exploration est descriptive sur le holdout actuel; K=10 reste le protocole demandé pour le tableau du projet.
- Le sweep exploratoire a testé TOP_NEIGHBORS={8,24,48} et λ={0,0.72,1} sur 30 profils de validation. Le meilleur couple selon nDCG@10 est 8 / 1.00 (validation 0,7572; contrôle sur 553 profils 0,7249). λ=1 annule le bonus de diversité MMR; ne pas le choisir si la diversité est une exigence. `MAX_USERS` est un budget d’évaluation, pas un hyperparamètre appris.
- Le benchmark OULAD contient des baselines Popularité, Item-CF et TF-IDF, plus des variantes hybrides. Le split chronologique train/validation/test est documenté dans `reports/generated/calendar_evaluation.json`.
- L’application possède une interface étudiant, une API FastAPI, un tableau admin, une collecte terrain consentie et une affectation A/B persistante par participation.
- Le site hébergé a renvoyé 25 participations et 239 événements. Répartition observée : A=14, B=11, TN=16, TA=9.
- Une participation correspond à un navigateur inscrit, pas à une identité vérifiée; l’usage de plusieurs appareils peut compter plusieurs participations pour une même personne.
- Les moyennes online observées étaient complétion A 69,4 % (n=12) / B 75,0 % (n=9), quiz A 63,9 % (n=6) / B 61,1 % (n=6), satisfaction A 74,1 % (n=9) / B 67,4 % (n=9). Les p-values de Welch étaient 0,775, 0,857 et 0,597.

## Corrections faites dans le dépôt

- Le tableau d’étude lit l’API du site hébergé, y compris si `/admin` est ouvert sur localhost. Les interactions envoyées depuis une instance étudiante locale restent dans la base locale.
- Le calcul des comparaisons inclut maintenant `t` de Welch, `p` de Welch, Cohen’s `d`, les deux effectifs et les deux moyennes. Le dashboard les affiche une fois cette version déployée.
- Le navigateur rafraîchit le modèle terrain toutes les 60 secondes, pour voir les nouveaux signaux après la prochaine exécution ETL.
- Le rapport Markdown a été corrigé pour distinguer le split chronologique du benchmark complémentaire et pour inclure l’instantané A/B disponible.

## À terminer avant de considérer le rendu final

1. Déployer les changements du dépôt sur le site hébergé; le code actuellement observé en ligne n’exposait pas encore `t` et Cohen’s `d`.
2. Relancer l’ETL sur le site hébergé. Au relevé, l’état était « À recalculer après retrait » et le modèle n’était pas publié, malgré 25 participants et 239 événements. Vérifier ensuite l’état et l’horodatage ETL sur le dashboard.
3. Relever après déploiement les valeurs t, p, d, effectifs et moyennes depuis le dashboard, puis remplacer l’instantané du rapport si les données ont changé.
4. La dérive JS demande deux fenêtres de sept jours suffisamment remplies. La fenêtre précédente était vide, donc le statut restait « Données insuffisantes ».
5. Documenter l’approbation institutionnelle du protocole et les conditions de conservation/retrait; le dépôt seul ne prouve pas cette validation.
6. Régénérer `reports/rapport_piste4.pdf` et les captures depuis le Markdown corrigé. Le PDF actuel date du 27 décembre et ne contient pas les dernières corrections.

## Différence entre local et hébergé

La base locale `data/processed/field_study.sqlite3` avait 1 participation et 7 événements au moment de la revue. Le serveur hébergé avait 25 participations et 239 événements. Ce sont deux bases indépendantes; les chiffres du serveur ne sont pas copiés dans le fichier SQLite local.
