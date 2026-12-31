# Protocole de l’étude terrain EduRec

## Objectif

Comparer le classement A (popularité OULAD) et le classement B (hybride avec MMR et signal terrain si disponible). L’affectation est aléatoire et stable pour une participation. Les cours du catalogue sont des exemples pédagogiques associés de manière indicative aux modules OULAD.

## Préparation

Obtenir l’accord de l’établissement et définir avec l’encadrant les conditions de collecte, la durée de conservation et la procédure de retrait. Informer les étudiants des finalités, des données recueillies et des modalités de retrait. Prévoir un hébergement institutionnel adapté avant toute collecte sur plusieurs appareils. Le serveur fourni est un prototype local.

Recruter volontairement 20 à 30 étudiants TN/TA. La cohorte est déclarative et les identifiants représentent des participations de navigateur, sans vérification d’identité. Éviter les inscriptions multiples et documenter les écarts. Aucun participant réel n’a été recruté par le développement du logiciel.

## Collecte

1. Créer le profil local et sélectionner les cours.
2. Dans « Étude facultative », lire l’information et accepter explicitement la participation.
3. Consulter les suggestions, ouvrir une leçon, la marquer terminée, réaliser son quiz et répondre au questionnaire de satisfaction.
4. Suivre les compteurs du tableau administrateur. Une paire participation / type d’événement / module compte une seule fois. Les scores répétés remplacent la valeur précédente.
5. Viser 150 à 250 événements distincts réels. Les clics de démonstration ne constituent pas une étude terrain.
6. Le retrait supprime les événements individuels liés à la participation et invalide le modèle terrain, qui sera recalculé si les seuils restent atteints.

## Analyse

Le tableau présente la complétion parmi les cours ouverts, les scores moyens de quiz et de satisfaction, par participation et par groupe. Les moyennes sont affichées à partir de cinq observations par groupe et métrique. Le test de Welch est exploratoire. Les valeurs manquantes et le biais de participation doivent être discutés. Un effectif faible ne permet pas de conclure à un gain fiable.

## ETL

Toutes les 60 secondes, le processus lit les événements consentis, normalise les scores déjà compris entre 0 et 1, vérifie les seuils de 20 participations et 150 événements, puis valide chronologiquement les signaux sur les 20 % derniers labels. Les moyennes par module sont régularisées et publiées uniquement avec au moins cinq participants par module. Le modèle final est ajusté sur les labels disponibles après validation. Le classement B incorpore le signal disponible avec un poids de 0,15. La dérive affichée compare les distributions des modules sur deux fenêtres de sept jours avec au moins dix événements chacune.

## Limites

Les données de l’étude sont pseudonymisées et stockées sur le serveur local. La suppression ne peut pas annuler des résultats déjà observés. Aucun résultat causal ni garantie de confidentialité différentielle de la collecte terrain n’est établi. L’affectation et les interactions reposent sur le navigateur de démonstration. Documenter toute évolution du modèle pendant l’étude et valider le protocole avec l’encadrant avant le lancement.
