# Protocole préparatoire pour l’étude TN/TA

## État

Ce document prépare une collecte réelle. Il ne constitue pas une autorisation institutionnelle, un avis juridique ni une preuve de consentement. Ne pas recruter ni saisir de ligne avant validation par l’encadrant/l’établissement et information des participants.

## Objectif et comparaison

Comparer en conditions contrôlées deux classements de ressources OULAD :

- **A — Popularité :** ressources les plus consultées dans le module et la présentation choisis.
- **B — Hybride :** similarité item-item, affinité de contenu et popularité, avec MMR pour le reclassement.

Attribuer aléatoirement un bras par participant et conserver ce bras pendant l’étude. Après consentement, préparer un fichier texte local ne contenant qu’un code aléatoire opaque par personne, puis lancer :

```powershell
python scripts/randomize_field_arms.py --codes data/field/participant_codes.txt
```

Le script produit une attribution A/B équilibrée dans `data/field/arm_assignment.csv`; garder ce fichier local et protégé. Viser la plage demandée dans le sujet : 20–30 étudiants TN/TA et 150–250 événements d’interaction au total. L’analyse finale doit rapporter les effectifs réels, les abandons et les limites; ne pas compléter les effectifs par simulation.

## Consentement et minimisation

Avant l’étude, faire valider la notice et le formulaire de consentement par l’encadrant et l’établissement. Expliquer l’objectif, les événements collectés, la durée de conservation, les personnes autorisées à consulter le fichier, le retrait possible et le contact responsable. Ne collecter ni nom, ni courriel, ni numéro étudiant, ni texte libre. Utiliser un code aléatoire opaque remis au participant; ne pas conserver de table de correspondance avec l’identité. Une ligne représente un événement, avec uniquement le module, l’identifiant public de ressource OULAD, l’heure UTC, le bras, le type d’événement et l’état de consentement.

Le CSV brut reste dans un emplacement local protégé pour l’analyse autorisée. Ne pas l’envoyer à l’API de démonstration. Après vérification, ne partager que le résumé agrégé produit par le validateur et respecter la durée de conservation approuvée.

## Événements à noter

`recommendation_shown` pour une ressource affichée, `opened` lorsqu’elle est ouverte, `useful` ou `not_useful` pour un retour explicite. Utiliser les mêmes définitions dans les deux bras. Le fichier ne doit contenir que des événements réellement observés et acceptés par les participants.

## Format et contrôle

Remplir une copie de `data/field/interactions_template.csv`, puis lancer depuis la racine du projet :

```powershell
python scripts/validate_field_data.py --input data/field/interactions.csv
```

Le validateur vérifie le schéma, les consentements, les dates, les types d’événement, les codes anonymes, les bras A/B, 20–30 codes distincts, 150–250 lignes et la présence des deux bras. Il écrit un résumé sans code participant dans `reports/generated/terrain_summary.json` seulement si les contrôles passent.

## Interprétation

Comparer d’abord le taux d’ouverture (ouvertures / recommandations affichées) et le taux de retour utile (retours utiles / ouvertures) entre les bras. Décrire les intervalles d’incertitude et la petite taille d’échantillon; ne pas interpréter une différence descriptive comme un effet causal sans protocole et analyse adaptés. Examiner également les expositions par type de ressource et documenter les catégories non exposées.
