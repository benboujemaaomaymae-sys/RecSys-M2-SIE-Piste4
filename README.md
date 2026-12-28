---
title: EduRec
sdk: docker
app_port: 7860
---

# EduRec

Système de recommandation éducatif, Master SIE, piste 4.

Version de démonstration avec FastAPI, données OULAD agrégées et classement local. La configuration Render est fournie dans `render.yaml`.

Voir `README_DEPLOIEMENT.md` pour les étapes de déploiement. L’étude terrain est désactivée sur le service de démonstration.

## Hugging Face Spaces

Créer un Space avec le SDK Docker et le matériel CPU Basic. Copier les fichiers du dépôt dans le Space. Le Dockerfile construit l’application et décompresse les modèles OULAD. L’étude terrain reste désactivée par défaut.
