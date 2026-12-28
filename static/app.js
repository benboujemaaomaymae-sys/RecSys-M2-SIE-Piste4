const PROFILE_KEY = 'edurec.profile.v1';
const LAMBDA_KEY = 'edurec.lambda.v1';
let catalog = [];
let model = {};
let profile = null;

const $ = (selector) => document.querySelector(selector);
const categories = () => [...new Set(catalog.map(item => item.category))].sort();
const getProfile = () => { try { return JSON.parse(localStorage.getItem(PROFILE_KEY)); } catch { return null; } };
const saveProfile = () => localStorage.setItem(PROFILE_KEY, JSON.stringify(profile));

async function loadPublicModel() {
  const started = performance.now();
  const [catRes, modelRes] = await Promise.all([fetch('/api/catalog'), fetch('/api/model')]);
  if (!catRes.ok || !modelRes.ok) throw new Error('Impossible de charger le modèle OULAD. Lancez scripts/build_ondevice_model.py.');
  const cat = await catRes.json();
  const rawModel = await modelRes.json();
  catalog = cat.items;
  model = rawModel.neighbors;
  $('#runtime').textContent = `Modèle ${cat.version} · chargé en ${Math.round(performance.now() - started)} ms`;
  const modules = [...new Set(catalog.map(x => x.module))].sort();
  for (const id of ['module-select', 'module-filter']) {
    const select = document.getElementById(id);
    for (const code of modules) {
      const option = document.createElement('option'); option.value = code; option.textContent = code; select.append(option);
    }
  }
  const labels = {page:'Pages', oucontent:'Contenus de cours', quiz:'Quiz', forumng:'Forums', resource:'Documents', url:'Liens', glossary:'Glossaires', questionnaire:'Questionnaires', homepage:'Accueil', folder:'Dossiers', ouwiki:'Wikis', htmlactivity:'Activités interactives', externalquiz:'Quiz externes', repeatactivity:'Activités répétées', subpage:'Sous-pages', sharedsubpage:'Sous-pages partagées', dualpane:'Vues doubles', dataplus:'Bases de données', oucollaborate:'Séances collaboratives', ouelluminate:'Séances en ligne'};
  const preferred = ['oucontent','quiz','questionnaire'];
  const common = preferred.filter(type => categories().includes(type));
  const choice = type => `<label class="type-choice"><input type="checkbox" value="${escapeHtml(type)}"><span>${escapeHtml(labels[type] || type)}</span></label>`;
  $('#type-options').innerHTML = common.map(choice).join('');
  $('#type-fieldset').addEventListener('change', event => {
    if (!event.target.matches('input[type="checkbox"]')) return;
    const count = document.querySelectorAll('.profile-type-options input:checked').length;
    const message = $('#profile-validation');
    if (count > 3) {
      event.target.checked = false;
      message.textContent = 'Vous pouvez choisir au maximum trois types de ressources.';
      message.classList.remove('hidden');
    } else if (count < 1) {
      message.textContent = 'Choisissez au moins un type pour continuer.';
      message.classList.remove('hidden');
    } else {
      message.textContent = '';
      message.classList.add('hidden');
    }
    updateChoiceCount();
  });
  profile = getProfile();
  syncConsentUI();
  recommend();
}

function updateChoiceCount() {
  const count = document.querySelectorAll('.profile-type-options input:checked').length;
  $('#choice-count').textContent = `${count} type${count > 1 ? 's' : ''} sélectionné${count > 1 ? 's' : ''} sur 3`;
}

function escapeHtml(value) { return String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }
function syncConsentUI() {
  const active = profile?.consent === true;
  if (active && profile.initialized && (!Array.isArray(profile.categories) || profile.categories.length < 1 || profile.categories.length > 3 || profile.categories.some(type => !['oucontent','quiz','questionnaire'].includes(type)))) {
    profile.initialized = false;
    saveProfile();
  }
  $('#consent-section').classList.toggle('hidden', active);
  $('#consent-status').textContent = active ? 'Profil actif sur cet appareil' : 'Profil non activé';
  $('#consent-status').classList.toggle('good', active);
  $('#onboarding').classList.toggle('hidden', !active || profile.initialized === true);
  $('#consent-local').checked = active;
  $('#consent-telemetry').checked = !!profile?.telemetry;
  $('#module-select').value = profile?.module || '';
  const selected = new Set(profile?.categories || []);
  document.querySelectorAll('.profile-type-options input').forEach(input => input.checked = selected.has(input.value));
  updateChoiceCount();
  $('#module-filter').value = profile?.module || '';
  $('#profile-summary').textContent = active
    ? `Préférences, retours et historique conservés localement · ${profile.history.length} ressource(s) marquée(s)`
    : 'Mode général : classement de popularité, sans profil personnel.';
}

function sendAggregate(eventType, latency = null) {
  if (!profile?.telemetry) return;
  fetch('/api/telemetry', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({event_type:eventType,latency_ms:latency})}).catch(()=>{});
}

function recommend() {
  const start = performance.now();
  const active = profile?.consent === true && profile.initialized === true;
  const selectedModule = $('#module-filter').value || (active ? profile.module : '');
  const seen = new Set(active ? profile.history : []);
  const dismissed = new Set(active ? profile.dismissed : []);
  const typeWeights = {};
  if (active) for (const type of profile.categories) typeWeights[type] = (typeWeights[type] || 0) + 1;
  if (active) for (const itemId of profile.history) {
    const item = catalog.find(x => x.id === itemId);
    if (item) typeWeights[item.category] = (typeWeights[item.category] || 0) + .5;
  }
  if (active) for (const [itemId, vote] of Object.entries(profile.feedback || {})) {
    const item = catalog.find(x => x.id === itemId);
    if (item && vote > 0) typeWeights[item.category] = (typeWeights[item.category] || 0) + 1.5;
  }
  const raw = new Map();
  if (active) for (const itemId of profile.history) {
    for (const neighbor of (model[itemId] || [])) {
      raw.set(neighbor.id, (raw.get(neighbor.id) || 0) + neighbor.similarity);
    }
  }
  const items = catalog.filter(item => (!selectedModule || item.module === selectedModule) && !seen.has(item.id) && !dismissed.has(item.id));
  const maxPopularity = Math.max(1, ...items.map(x => x.popularity));
  const cfValues = items.map(item => raw.get(item.id) || 0);
  const contentValues = items.map(item => typeWeights[item.category] || 0);
  const scaleArray = values => { const low=Math.min(...values,0), high=Math.max(...values,0); return values.map(v=>high>low?(v-low)/(high-low):0); };
  const cfScaled = scaleArray(cfValues), contentScaled = scaleArray(contentValues);
  const scored = items.map((item, index) => {
    const cf = cfValues[index], content = contentValues[index];
    const popularity = item.popularity / maxPopularity;
    const relevance = active ? .66 * cfScaled[index] + .22 * contentScaled[index] + .12 * popularity : popularity;
    return {...item, relevance, cf, content};
  });
  const lambda = 0.72;
  const chosen = [];
  while (chosen.length < 10 && scored.length) {
    let best = null, bestScore = -Infinity;
    for (const item of scored) {
      if (chosen.some(x => x.id === item.id)) continue;
      const similarity = chosen.reduce((max, prior) => Math.max(max, itemSimilarity(item.id, prior.id)), 0);
      const mmr = lambda * item.relevance - (1 - lambda) * similarity;
      if (mmr > bestScore) { best = item; bestScore = mmr; }
    }
    if (!best) break;
    chosen.push({...best, mmr:bestScore});
  }
  renderRecommendations(chosen, active);
  const elapsed = performance.now() - start;
  $('#runtime').textContent = `Classement calculé sur l’appareil en ${elapsed.toFixed(1)} ms · aucun profil transmis`;
  sendAggregate('recommendation_view', elapsed);
}

function normalize(value, map) {
  const vals = map instanceof Map ? [...map.values()] : Object.values(map);
  if (!vals.length) return 0;
  const lo = Math.min(...vals), hi = Math.max(...vals);
  return hi > lo ? (value - lo) / (hi - lo) : 0;
}
function itemSimilarity(a, b) { return (model[a] || []).find(x => x.id === b)?.similarity || (model[b] || []).find(x => x.id === a)?.similarity || 0; }
function renderRecommendations(items, active) {
  const root = $('#recommendations');
  if (!items.length) { root.innerHTML = '<div class="empty">Aucune ressource candidate. Choisissez un autre module ou effacez des éléments marqués.</div>'; return; }
  root.innerHTML = items.map((item, index) => `<article class="resource-card"><div class="resource-number">${String(index+1).padStart(2,'0')}</div><div class="resource-main"><div class="resource-head"><h3>${escapeHtml(item.title)}</h3><span class="score">${Math.round(item.relevance*100)}%</span></div><div class="resource-meta"><span>${escapeHtml(item.module)} · ${escapeHtml(item.presentation)}</span><span>${escapeHtml(item.category)}${item.week === null ? '' : ` · semaine ${item.week}`}</span></div><p>${active ? explain(item) : 'Ressource fréquemment consultée dans le jeu OULAD.'}</p><div class="resource-actions"><button data-action="seen" data-id="${item.id}">Marquer consultée</button><button data-action="useful" data-id="${item.id}">Utile</button><button data-action="dismiss" data-id="${item.id}">Masquer</button></div></div></article>`).join('');
  root.querySelectorAll('button').forEach(button => button.addEventListener('click', () => updateLocal(button.dataset.id, button.dataset.action)));
}
function explain(item) {
  if (item.cf > 0 && item.content > 0) return 'Parcours similaires et type de ressource déjà choisi dans vos préférences locales.';
  if (item.cf > 0) return 'Ressource proche d’éléments de votre historique local.';
  if (item.content > 0) return 'Correspond à un type de ressource sélectionné sur cet appareil.';
  return 'Populaire dans le catalogue OULAD de ce module.';
}
function updateLocal(itemId, action) {
  if (!profile?.consent || !profile.initialized) return;
  if (action === 'seen' && !profile.history.includes(itemId)) profile.history.push(itemId);
  if (action === 'useful') { profile.feedback[itemId] = 1; if (!profile.history.includes(itemId)) profile.history.push(itemId); }
  if (action === 'dismiss') { profile.dismissed.push(itemId); profile.feedback[itemId] = -1; }
  saveProfile();
  if (action === 'useful') sendAggregate('feedback_useful');
  if (action === 'dismiss') sendAggregate('feedback_not_useful');
  syncConsentUI(); recommend();
}

$('#accept-consent').addEventListener('click', () => {
  if (!$('#consent-local').checked) { $('#consent-status').textContent = 'Cochez le consentement local pour activer le profil.'; return; }
  profile = {consent:true,telemetry:$('#consent-telemetry').checked,initialized:false,module:'',categories:[],history:[],dismissed:[],feedback:{},consentDate:new Date().toISOString()};
  saveProfile(); syncConsentUI(); if (profile.telemetry) sendAggregate('consent_accepted');
  $('#onboarding').scrollIntoView({behavior:'smooth',block:'center'});
});
$('#decline-consent').addEventListener('click', () => { if (profile?.telemetry) sendAggregate('consent_withdrawn'); localStorage.removeItem(PROFILE_KEY); profile = null; syncConsentUI(); recommend(); });
$('#save-profile').addEventListener('click', () => {
  const selectedCategories = [...document.querySelectorAll('.profile-type-options input:checked')].map(x => x.value);
  if (selectedCategories.length < 1 || selectedCategories.length > 3) {
    $('#profile-validation').textContent = 'Choisissez au moins un type de ressource avant de continuer.';
    $('#profile-validation').classList.remove('hidden');
    return;
  }
  profile.module = $('#module-select').value;
  profile.categories = selectedCategories;
  profile.initialized = true; saveProfile(); syncConsentUI(); recommend(); $('#moteur').scrollIntoView({behavior:'smooth'});
  $('#profile-validation').textContent = '';
  $('#profile-validation').classList.add('hidden');
});
$('#module-filter').addEventListener('change', recommend);
$('#refresh').addEventListener('click', recommend);
$('#reset-profile').addEventListener('click', () => { if (profile?.telemetry) sendAggregate('profile_reset'); localStorage.removeItem(PROFILE_KEY); profile = null; syncConsentUI(); recommend(); });

loadPublicModel().catch(error => { $('#recommendations').innerHTML = `<div class="error">${escapeHtml(error.message)}</div>`; });
