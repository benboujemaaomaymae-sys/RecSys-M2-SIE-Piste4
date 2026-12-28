if (localStorage.getItem('edurec.student.signedOut') === '1') location.replace('/');
window.addEventListener('storage', event => {
  if (event.key === 'edurec.student.signedOut' || event.key === 'edurec.student.profile' || event.key === null) location.replace('/');
});
const lessons = [
  {title:'Machine Learning', intro:'Découvrir comment un modèle apprend à partir de données.',
   sections:[['Principe','Un modèle apprend une relation entre des exemples et une cible. En apprentissage supervisé, les exemples comportent des étiquettes.'],
   ['Exemple','Pour prédire le prix d’un logement, on peut utiliser sa surface comme variable et son prix comme cible. On ajuste le modèle sur les données d’entraînement.'],
   ['Évaluation','Gardez des exemples de test séparés. Une erreur faible sur le train et élevée sur le test peut indiquer un surapprentissage.']]},
  {title:'Java', intro:'Les bases des variables, méthodes et classes en Java.',
   sections:[['Variables','Une variable possède un type. Par exemple, int age = 20; déclare un entier.'],
   ['Méthodes','Une méthode regroupe des instructions réutilisables. int doubler(int n) { return 2 * n; } renvoie le double de n.'],
   ['Classes','Une classe décrit des données et des comportements. Une classe Livre peut contenir un titre et une méthode afficherTitre.']]},
  {title:'Python', intro:'Manipuler des données simples avec Python.',
   sections:[['Listes','Une liste contient des éléments ordonnés. notes = [12, 15, 17] crée une liste de trois notes.'],
   ['Boucles','Une boucle for parcourt les éléments. Par exemple, for note in notes: permet de traiter chaque note.'],
   ['Fonctions','Une fonction définie avec def peut recevoir des valeurs et renvoyer un résultat avec return.']]},
  {title:'Bases de données', intro:'Comprendre les tables et les requêtes relationnelles.',
   sections:[['Tables','Une table organise les données en lignes et colonnes. Une table Livre peut avoir un identifiant et un titre.'],
   ['Relations','Une clé primaire identifie une ligne. Une clé étrangère permet de relier deux tables.'],
   ['Lecture','SELECT titre FROM Livre permet de lire les titres de la table Livre.']]}
];
lessons.push(
  {title:'Algorithmique', intro:'Comprendre la recherche, le tri et la complexité.',
   sections:[['Recherche linéaire','Parcourir une liste jusqu’à trouver une valeur demande au plus n comparaisons pour n éléments.'],
   ['Recherche dichotomique','Dans une liste triée, comparez la cible au milieu puis gardez la moitié pertinente.'],
   ['Complexité','La notation O(n) décrit une croissance linéaire. Une recherche dichotomique demande O(log n) comparaisons.']]},
  {title:'Statistiques', intro:'Résumer des données et interpréter leur dispersion.',
   sections:[['Moyenne','La moyenne de 2, 4 et 6 vaut (2 + 4 + 6) / 3 = 4.'],
   ['Médiane','Après tri, la médiane est la valeur centrale. Pour un effectif pair, prenez la moyenne des deux valeurs centrales.'],
   ['Dispersion','L’écart type mesure la dispersion autour de la moyenne. Deux séries de même moyenne peuvent avoir des écarts types différents.']]},
  {title:'Développement Web', intro:'Structurer et mettre en forme une page avec HTML et CSS.',
   sections:[['Structure HTML','Un document HTML organise son contenu avec des éléments comme h1 pour un titre et p pour un paragraphe.'],
   ['Présentation CSS','Une règle comme p { color: teal; } applique une couleur aux paragraphes.'],
   ['Mise en page','CSS Grid permet de disposer des éléments en lignes et colonnes. Une règle responsive adapte la page à la largeur de l’écran.']]}
);
const el = id => document.getElementById(id);
const key = 'edurec.reader.name';
function showSession(name) {
  el('entry').hidden = !!name;
  el('library').hidden = !name;
  el('welcome').textContent = name ? 'Bienvenue, ' + name : '';
  el('reader').hidden = true;
  el('course-grid').hidden = false;
}
function readCourse(index, guided = false) {
  const course = guided ? alternativeLessons[index] : lessons[index];
  window.EduStudy?.event('open', courseMap[index].module);
  if (localStorage.getItem('edurec.student.profile') && localStorage.getItem('edurec.student.signedOut') !== '1') {
    try {
      const history = JSON.parse(localStorage.getItem('edurec.course.history') || '[]');
      const slug = courseMap[index].slug;
      localStorage.setItem('edurec.course.history', JSON.stringify([...history.filter(x => x !== slug), slug].slice(-50)));
    } catch {}
  }
  el('course-title').textContent = course.title;
  el('course-reference').textContent = 'Correspondance de démonstration : module OULAD ' + courseMap[index].module;
  const official = [
    ['Google — Machine Learning Crash Course','https://developers.google.com/machine-learning/crash-course?hl=fr'],
    ['Oracle — Apprendre Java','https://dev.java/learn/'],
    ['Python — Tutoriel officiel','https://docs.python.org/fr/3/tutorial/'],
    ['PostgreSQL — Tutoriel SQL','https://www.postgresql.org/docs/current/tutorial.html'],
    ['Python — Techniques de tri','https://docs.python.org/fr/3/howto/sorting.html'],
    ['NIST — Manuel statistique','https://www.itl.nist.gov/div898/handbook/'],
    ['MDN — HTML','https://developer.mozilla.org/fr/docs/Web/HTML']
  ];

  el('lesson').replaceChildren();
  course.sections.forEach(([title, body]) => {
    const h = document.createElement('h3'), p = document.createElement('p');
    h.textContent = title; p.textContent = body; el('lesson').append(h,p);
  });
  const link = document.createElement('a');
  link.href = official[index][1]; link.textContent = 'Ouvrir le cours complet : '+official[index][0];
  link.target = '_blank'; link.rel = 'noopener noreferrer'; link.className = 'official-course';
  el('lesson').append(link);
  const complete = document.createElement('button');
  complete.className = 'btn primary';
  complete.textContent = 'Marquer ce cours terminé';
  complete.onclick = () => {
    window.EduStudy?.event('complete', courseMap[index].module);
    complete.textContent = 'Cours marqué terminé';
    complete.disabled = true;
  };
  el('lesson').append(complete);
  attachActivities(index, guided);
  attachRating(index, course.title);
  const alternative = document.createElement('button');
  alternative.className = 'btn outline';
  alternative.textContent = guided ? 'Voir la leçon initiale' : 'Essayer la leçon alternative';
  alternative.onclick = () => {
    const url = new URL(location.href);
    url.searchParams.set('cours', courseSlugs[index]);
    if (guided) url.searchParams.delete('variante');
    else url.searchParams.set('variante','guide');
    history.pushState({}, '', url);
    readCourse(index, !guided);
  };
  el('lesson').append(alternative);
  el('course-grid').hidden = true; el('reader').hidden = false;
  el('reader').scrollIntoView({behavior:'smooth'});
}
lessons.forEach((course,index) => {
  const card = document.createElement('article'); card.className = 'course-card';
  const title = document.createElement('h2'), intro = document.createElement('p'), button = document.createElement('button');
  title.textContent = course.title; intro.textContent = course.intro;
  button.className = 'btn primary'; button.textContent = 'Lire le cours';
  button.addEventListener('click', () => readCourse(index));
  card.append(title,intro,button); el('course-grid').append(card);
});
el('entry-form').addEventListener('submit', event => {
  event.preventDefault(); const name = el('display-name').value.trim();
  if (!name) return;
  localStorage.setItem(key,name); showSession(name);
});
el('leave').addEventListener('click', () => {location.href='/';});
el('back').addEventListener('click', () => {el('reader').hidden=true; el('course-grid').hidden=false;});
let studentProfile = null;
try { studentProfile = JSON.parse(localStorage.getItem('edurec.student.profile')); } catch {}
showSession(studentProfile?.name || 'Étudiant');

const requested = new URLSearchParams(location.search).get('cours');
const courseSlugs = courseMap.map(c => c.slug);
function openRequested() {
  const index = courseSlugs.indexOf(requested);
  if (index >= 0) readCourse(index, new URLSearchParams(location.search).get('variante') === 'guide');
}
el('entry-form').addEventListener('submit', openRequested);
openRequested();


window.addEventListener('popstate', () => {
  if (new URLSearchParams(location.search).get('cours')) { location.reload(); }
  else { el('reader').hidden=true; el('course-grid').hidden=false; }
});

window.addEventListener('pageshow', event => {
  if (event.persisted) location.reload();
});
