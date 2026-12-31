# Provenance des données OULAD

Le jeu de données utilisé est l’Open University Learning Analytics Dataset (OULAD), publié par ses auteurs sur Figshare, DOI `10.6084/m9.figshare.5081998.v1`. Les CSV de ce projet peuvent être rangés directement dans `data/` ou dans `data/Oulad/`.

- Référence : Kuzilek, J., Hlosta, M. & Zdrahal, Z. (2017). *OULAD: Open University Learning Analytics Dataset*.
- Archive officielle de contrôle : `anonymisedData.zip`, 46 750 706 octets, MD5 `7412686fd77cf0e0ee1e8c3e9b354308`.
- Les fichiers CSV extraits ont été vérifiés contre l’archive : même contenu après normalisation des cellules vides et de `?`; `studentVle.csv` est identique octet par octet.
- Le modèle utilise uniquement `studentVle.csv` (clics VLE) et `vle.csv` (catalogue public). Les autres tables sont conservées comme source, mais pas utilisées dans les recommandations.

Les données publiées sont anonymisées. Le pipeline remplace aussi l’identifiant source par une clé hachée à sel aléatoire, non conservé. Les clics mesurent une activité observée, pas la satisfaction ou l’apprentissage.
