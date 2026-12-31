# Expériences complémentaires OULAD

Trois graines (0, 1, 2), 200 profils tirés par graine avant filtrage des cibles. Les effectifs retenus figurent dans le JSON.
Le découpage utilise le quantile 80 % du dernier jour par module et présentation. Les paires après ce seuil sont exclues du train.
Le classement est limité à la présentation dominante du profil. Les poids de l'hybride sont fixés à 0,50 popularité, 0,35 CF et 0,15 type.
Les écarts types sont calculés sur les moyennes des trois graines. Les échantillons peuvent se recouper.

| Méthode | P@10 | R@10 | nDCG@10 |
|---|---:|---:|---:|
| popularite | 0.59159 ± 0.01089 | 0.39208 ± 0.01638 | 0.70661 ± 0.01816 |
| item_cf | 0.30508 ± 0.00619 | 0.14746 ± 0.00674 | 0.33593 ± 0.00695 |
| svd | 0.56539 ± 0.00614 | 0.35738 ± 0.01614 | 0.65326 ± 0.01605 |
| hybride | 0.51128 ± 0.00850 | 0.30705 ± 0.02162 | 0.58460 ± 0.01884 |
| sans_popularite | 0.27046 ± 0.00832 | 0.12657 ± 0.00800 | 0.28469 ± 0.01151 |
| sans_cf | 0.55869 ± 0.00509 | 0.34992 ± 0.02188 | 0.65503 ± 0.02024 |
| sans_contenu | 0.54520 ± 0.00982 | 0.34432 ± 0.01511 | 0.63475 ± 0.01972 |
| fedmf_sigma_0.0 | 0.10726 ± 0.00760 | 0.06078 ± 0.00171 | 0.11779 ± 0.00993 |
| fedmf_sigma_2.0 | 0.10422 ± 0.00454 | 0.06321 ± 0.00432 | 0.10915 ± 0.00615 |
| hybride_mmr | 0.47904 ± 0.00865 | 0.34596 ± 0.02147 | 0.57529 ± 0.01992 |

## SVD et ablation

La SVD tronquée utilise 24 composantes sur la matrice train creuse. Les variantes sans popularité, sans CF et sans contenu retirent un signal et utilisent des poids fixes sur les signaux restants. MMR pénalise ici la répétition des types.
Les résultats sont exploratoires. Le choix des poids n'a pas été optimisé sur une validation indépendante.

## Confidentialité différentielle : simulation

La simulation de factorisation calcule un gradient par utilisateur, limite sa norme L2 à C=1 et ajoute au gradient agrégé un bruit gaussien d'écart type sigma*C avec sigma=2. Elle compare aussi sigma=0.
Pour 5 tours à participation complète, la borne RDP théorique convertie en (epsilon, delta) donne epsilon <= 6.003 pour delta=1e-5.
Cette borne suppose un registre public fixé, un dénominateur fixe, une relation d'ajout ou retrait d'un utilisateur et un tirage privé frais. Elle concerne uniquement la publication des paramètres globaux. Le tirage des profils dans ce script et les métriques publiées ne sont pas protégés par cette borne.
Les graines rendent l'expérience reproductible. Cette simulation locale ne fournit aucune garantie de confidentialité pour les fichiers de résultats et n'est pas déployée dans le navigateur.

## Reproduction

```powershell
python scripts/extended_experiments.py --seeds 0,1,2 --users 200
```

Les résultats détaillés sont dans `reports/generated/extended_experiments.json`. Ce protocole diffère du benchmark principal.
