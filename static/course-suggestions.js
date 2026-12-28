const root = document.getElementById('course-suggestions');
function readLocal(key, fallback) {
  try { return JSON.parse(localStorage.getItem(key)) || fallback; } catch { return fallback; }
}
let signals = null;
function renderSuggestions() {
  if (!root) return;
  const student = readLocal('edurec.student.profile', {});
  const preferred = Array.isArray(student.subjects) ? student.subjects : [];
  const ratings = readLocal('edurec.course.ratings', {});
  const history = readLocal('edurec.course.history', []);
  const items = courseMap.filter(c => preferred.includes(c.title));
  const rating = name => {
    const n = Number(ratings[name]);
    return Number.isInteger(n) && n >= 1 && n <= 5 ? n : null;
  };
  const viewed = courseMap.filter(c => history.includes(c.slug));
  const liked = courseMap.filter(c => (rating(c.title) ?? 0) >= 4);
  const warm = viewed.length > 0 || Object.values(ratings).some(n => Number(n) >= 1 && Number(n) <= 5);
  const candidates = [];
  const study = window.EduStudy?.participation();
  const field = window.EduStudy?.getModel()?.signals || {};
  root.replaceChildren();
  for (const course of items) {
    const index = courseMap.indexOf(course), alt = alternativeLessons[index], note = rating(course.title);
    const alternative = note !== null && note <= 2;
    if (alternative && (rating(alt.title) ?? 5) <= 2) {
      const p = document.createElement('p'); p.textContent = course.title + ' : aucune autre leçon disponible.'; root.append(p); continue;
    }
    const pop = signals?.popularity?.[course.module] ?? 0;
    const cf = viewed.length ? viewed.reduce((s,v) => s + (signals?.module_similarity?.[v.module]?.[course.module] || 0),0)/viewed.length : 0;
    const content = liked.length ? Math.max(...liked.map(v => course.tags.filter(t => v.tags.includes(t)).length / new Set([...course.tags,...v.tags]).size)) : 0;
    const personal = note === null ? .5 : (note-1)/4;
    let relevance = warm ? .35*pop + .30*cf + .20*content + .15*personal : pop;
    if (study?.arm === 'A') relevance = pop;
    else if (study?.arm === 'B' && field[course.module] !== undefined)
      relevance = .85*relevance + .15*field[course.module];
    candidates.push({...course,alt,note,alternative,relevance});
  }
  const similarity = (a,b) => a.tags.filter(t => b.tags.includes(t)).length / new Set([...a.tags,...b.tags]).size;
  const ranked = study?.arm === 'A' ? candidates.sort((a,b)=>b.relevance-a.relevance) :
    EduRanking.mmr(candidates,candidates.length,similarity);
  for (const item of ranked) {
    const a=document.createElement('a'), title=document.createElement('b'), desc=document.createElement('span');
    a.href='/static/courses.html?cours='+item.slug+(item.alternative?'&variante=guide':'');
    title.textContent=item.alternative?item.alt.title:item.title;
    desc.textContent=(item.alternative?'Alternative après votre note de '+item.note+'/5':item.note?'Votre note : '+item.note+'/5':'Pas encore évalué')+' · OULAD '+item.module+' · Lire →';
    a.append(title,desc);root.append(a);
    if (study) EduStudy.event('exposure',item.module);
  }
  const mode=document.getElementById('ranking-mode');
  if (mode) mode.textContent=study?.arm==='A'?'Étude · classement par popularité OULAD' : !signals?'Signaux OULAD indisponibles ou en chargement.' : warm ?
    'Mode personnalisé · voisins OULAD agrégés, sujets et notes locales · MMR' : 'Mode découverte · popularité OULAD · MMR';
}
renderSuggestions();
fetch('/api/course-signals').then(r=>{if(!r.ok)throw new Error();return r.json();}).then(s=>{signals=s;renderSuggestions();}).catch(()=>{});
window.addEventListener('storage',renderSuggestions);
window.addEventListener('pageshow',renderSuggestions);
window.addEventListener('edurec:settings',renderSuggestions);
window.addEventListener('edurec:study-model',renderSuggestions);
EduRanking.refreshSettings();
