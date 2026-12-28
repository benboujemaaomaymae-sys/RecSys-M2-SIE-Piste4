# EduRec — déploiement de démonstration

Ce paquet contient le site, les modèles agrégés OULAD et les résultats hors ligne. Il ne contient pas les bases SQLite, les profils locaux, les environnements virtuels ou les données terrain.

## Render

1. Créer un dépôt GitHub et y placer le contenu de ce dossier à la racine.
2. Dans Render, choisir New > Blueprint, connecter le dépôt et sélectionner render.yaml.
3. Vérifier que le plan sélectionné est gratuit puis lancer le déploiement.
4. Ouvrir l’adresse HTTPS indiquée par Render et la partager sur WhatsApp.

Le service gratuit peut se mettre en veille et son disque est éphémère. L’étude terrain est désactivée sur cette instance de démonstration. Pour une collecte réelle, prévoir un hébergement persistant et faire valider le protocole et les conditions de traitement par l’établissement avant d’activer cette fonctionnalité.

## Exécution locale

Installer les dépendances avec `pip install -r requirements.txt`, puis lancer `uvicorn app:app --host 127.0.0.1 --port 8001`.
