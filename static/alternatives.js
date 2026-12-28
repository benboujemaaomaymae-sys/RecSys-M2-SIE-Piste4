const alternativeLessons = [
  {title:'Machine Learning : classification', sections:[
    ['Classer des exemples','Une classification attribue une catégorie, par exemple spam ou non-spam, à chaque exemple.'],
    ['Entraîner un modèle','Un arbre de décision apprend des règles à partir d’exemples étiquetés. Une règle peut comparer une variable à un seuil.'],
    ['Mesurer les erreurs','Sur des données de test, comptez les prédictions correctes. Une matrice de confusion distingue les types d’erreurs.']]},
  {title:'Java : les collections', sections:[
    ['Les listes','ArrayList<String> permet de conserver des chaînes dans une liste ordonnée. add ajoute un élément et get le lit par indice.'],
    ['Parcourir une liste','Avec for (String nom : noms) { System.out.println(nom); }, on affiche chaque nom.'],
    ['Les ensembles','HashSet conserve des éléments uniques. Ajouter deux fois la même chaîne ne crée pas de doublon.']]},
  {title:'Python : dictionnaires', sections:[
    ['Associer des valeurs','Un dictionnaire comme notes = {"Ana": 14, "Ali": 16} associe des clés à des valeurs.'],
    ['Lire et modifier','notes["Ana"] lit la valeur associée à Ana. notes["Ana"] = 15 la modifie. get permet de fournir une valeur par défaut.'],
    ['Parcourir les éléments','for nom, note in notes.items(): permet de parcourir les paires clé-valeur.']]},
  {title:'Bases de données : les jointures SQL', sections:[
    ['Deux tables','Livre(id, titre) et Emprunt(livre_id) peuvent être reliées par les identifiants des livres.'],
    ['Une jointure','SELECT Livre.titre FROM Livre JOIN Emprunt ON Livre.id = Emprunt.livre_id; retrouve les titres empruntés.'],
    ['Une jointure externe','LEFT JOIN conserve aussi les lignes de la table de gauche sans correspondance. Les colonnes manquantes valent NULL.']]}
];

alternativeLessons.push(
  {title:'Algorithmique : tri par insertion', sections:[
    ['Principe','Construisez une partie triée de la liste, puis insérez chaque nouvel élément à sa place.'],
    ['Exemple','Pour [3, 1, 2], insérez 1 avant 3, puis 2 entre 1 et 3. Le résultat est [1, 2, 3].'],
    ['Coût','Dans le pire cas, le nombre de comparaisons est proportionnel à n².']]},
  {title:'Statistiques : probabilités', sections:[
    ['Événement','Un événement est un ensemble de résultats possibles. Sur un dé équilibré, obtenir 6 a une probabilité de 1/6.'],
    ['Complément','La probabilité de ne pas obtenir 6 vaut 1 - 1/6 = 5/6.'],
    ['Indépendance','Pour deux lancers indépendants, la probabilité de deux 6 vaut (1/6) × (1/6).']]},
  {title:'Développement Web : formulaires HTML', sections:[
    ['Champs','Un formulaire peut contenir un champ input et une étiquette label associée.'],
    ['Validation','L’attribut required indique qu’un champ doit être renseigné avant la validation du formulaire.'],
    ['Bouton','Un bouton de type submit déclenche la soumission du formulaire.']]}
);
const alternativeQuiz = [
  [['Quel type de tâche attribue une catégorie ?', ['Classification','Régression'],0,'La classification prédit une classe.']],
  [['Quelle collection Java conserve une liste ordonnée ?', ['ArrayList','HashSet'],0,'ArrayList conserve l’ordre des éléments.']],
  [['Quelle méthode parcourt les paires d’un dictionnaire ?', ['items()','keys()'],0,'items() fournit les clés et les valeurs.']],
  [['Quelle jointure conserve les lignes de gauche sans correspondance ?', ['LEFT JOIN','INNER JOIN'],0,'LEFT JOIN conserve les lignes de gauche.']]
];

alternativeQuiz.push(
  [['Quelle opération construit progressivement une partie triée ?', ['Tri par insertion','Recherche linéaire'],0,'Le tri par insertion place chaque élément dans la partie triée.']],
  [['Quelle est la probabilité de ne pas obtenir 6 sur un dé équilibré ?', ['5/6','1/6'],0,'Le complément de 1/6 vaut 5/6.']],
  [['Quel attribut rend un champ obligatoire ?', ['required','color'],0,'required impose une valeur avant la soumission.']]
);
