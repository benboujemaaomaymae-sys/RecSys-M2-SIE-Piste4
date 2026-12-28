(() => {
  const panel = document.getElementById('oulad-panel');
  if (!panel) return;
  const list = document.getElementById('oulad-list'), mode = document.getElementById('oulad-mode');
  const lab = panel.dataset.lab === 'true';
  const filter = document.getElementById('oulad-module'), key = lab ? 'edurec.lab.oulad.activity' : 'edurec.oulad.activity';
  const clientKey = lab ? 'edurec.lab.federated.client' : 'edurec.federated.client';
  let catalog = [], neighbors = {}, fed = null, liveModel = null, loading = false;
  const read = () => {
    try { return JSON.parse(localStorage.getItem(key)) || {seen:[], dismissed:[], useful:[]}; }
    catch { return {seen:[], dismissed:[], useful:[]}; }
  };
  const save = state => localStorage.setItem(key, JSON.stringify(state));
  function predictTypes(state) {
    if (!fed || !state.seen.length) return {};
    const byId = new Map(catalog.map(x => [x.id,x]));
    const index = new Map(fed.types.map((t,i) => [t,i]));
    const history = state.seen.map(id => index.get(byId.get(id)?.category)).filter(i => i !== undefined);
    if (!history.length) return {};
    const n = fed.types.length, x = Array(2*n+1).fill(0);
    for (const i of history) x[i] += 1/history.length;
    x[n+history[history.length-1]] = 1; x[2*n] = 1;
    const weights = EduRanking.usePrivate() ? (liveModel?.weights || fed.private_weights) : fed.weights;
    const logits = fed.types.map((_,j) => x.reduce((s,v,i) => s + v * weights[i][j],0));
    const top = Math.max(...logits), exp = logits.map(v => Math.exp(v-top)), sum = exp.reduce((a,b)=>a+b,0);
    return Object.fromEntries(fed.types.map((t,i) => [t,exp[i]/sum]));
  }
  function render() {
    if (!catalog.length) return;
    const profile = localStorage.getItem('edurec.student.profile');
    if (!lab && !profile) return;
    const state = read(), seen = new Set(state.seen), dismissed = new Set(state.dismissed);
    const byId = new Map(catalog.map(x => [x.id,x]));
    const types = new Set([...state.seen, ...state.useful].map(id => byId.get(id)?.category).filter(Boolean));
    const predicted = predictTypes(state);
    const raw = new Map();
    for (const id of state.seen) for (const neighbor of neighbors[id] || [])
      raw.set(neighbor.id,(raw.get(neighbor.id)||0)+neighbor.similarity);
    const maxCF = Math.max(1e-9,...raw.values());
    const items = catalog.filter(x => (!filter.value || x.module === filter.value) && !seen.has(x.id) && !dismissed.has(x.id));
    const maxPop = Math.max(1,...items.map(x => x.popularity));
    const warm = state.seen.length > 0;
    const maxPred = Math.max(1e-9,...Object.values(predicted));
    const scored = items.map(x => {
      const cf = (raw.get(x.id)||0)/maxCF;
      const content = .6 * Number(types.has(x.category)) + .4 * ((predicted[x.category]||0)/maxPred);
      return {...x, cf, content, relevance: EduRanking.switchScore(warm,x.popularity/maxPop,cf,content)};
    });
    const similarity = (a,b) => Math.max(a.category === b.category ? .5 : 0,
      (neighbors[a.id] || []).find(v => v.id === b.id)?.similarity || 0,
      (neighbors[b.id] || []).find(v => v.id === a.id)?.similarity || 0);
    const ranked = EduRanking.mmr(scored,10,similarity);
    mode.textContent = (warm ? 'Mode personnalisé · voisins OULAD, types' + (fed ? (EduRanking.usePrivate() && liveModel?.round > 0 ? ' et modèle fédéré agrégé' : ' et prédiction FedAvg simulée' + (EduRanking.usePrivate() ? ' bruitée' : '')) : '') : 'Mode découverte · popularité OULAD') + ' · MMR λ = ' + EduRanking.getLambda().toFixed(2);
    list.replaceChildren();
    if (!ranked.length) { list.textContent = 'Aucune activité disponible pour ce module.'; return; }
    for (const x of ranked) {
      const card = document.createElement('article'); card.className = 'oulad-card';
      const top = document.createElement('div'); top.className = 'oulad-card-top';
      const type = document.createElement('span'); type.className = 'oulad-type';
      const labels = {oucontent:'Contenu de cours', quiz:'Quiz', questionnaire:'Questionnaire', homepage:'Accueil', forumng:'Forum', resource:'Document', url:'Lien'};
      type.textContent = labels[x.category] || x.category;
      const module = document.createElement('span'); module.className = 'oulad-module-tag';
      module.textContent = x.module + ' · ' + x.presentation;
      top.append(type,module);
      const title = document.createElement('h3'); title.textContent = x.title;
      const detail = document.createElement('p'); detail.className = 'oulad-reason';
      detail.textContent = warm && x.cf > 0 ? 'Proche de votre historique' : warm && types.has(x.category) ? 'Type déjà consulté' : 'Popularité du catalogue';
      const actions = document.createElement('div'); actions.className = 'oulad-actions';
      card.append(top,title,detail);
      for (const [action,label] of [['seen','Marquer consultée'],['useful','Utile'],['dismissed','Masquer']]) {
        const button = document.createElement('button'); button.type='button'; button.textContent=label;
        button.className = 'oulad-action';
        button.onclick = () => {
          const next = read(), field = action === 'dismissed' ? 'dismissed' : 'seen';
          if (!next[field].includes(x.id)) next[field].push(x.id);
          if (action === 'useful' && !next.useful.includes(x.id)) next.useful.push(x.id);
          save(next); render();
        };
        actions.append(button);
      }
      card.append(actions);
      list.append(card);
    }
  }
  async function load() {
    if (loading || catalog.length) return;
    loading = true; mode.textContent = 'Chargement du catalogue et des voisins…';
    try {
      const [c,n,f,l] = await Promise.all([fetch('/api/catalog'),fetch('/api/model'),fetch('/api/federated/activity').catch(()=>null),fetch('/api/federated/live/model').catch(()=>null)]);
      if (!c.ok || !n.ok) throw new Error();
      catalog = (await c.json()).items; neighbors = (await n.json()).neighbors;
      if (f?.ok) fed = await f.json();
      if (l?.ok) liveModel = await l.json();
      for (const module of [...new Set(catalog.map(x => x.module))].sort()) {
        const option = document.createElement('option'); option.value=module; option.textContent=module; filter.append(option);
      }
      render();
    } catch { mode.textContent = 'Catalogue indisponible. Fermez puis rouvrez cette section pour réessayer.'; }
    finally { loading = false; }
  }
  const train = document.getElementById('fed-train'), consent = document.getElementById('fed-consent'), status = document.getElementById('fed-status');
  train.addEventListener('click', async () => {
    if (!consent.checked) { status.textContent='Votre accord est nécessaire pour ce tour.'; return; }
    const state = read();
    const byId = new Map(catalog.map(x => [x.id,x]));
    if (state.seen.length < 3 || !fed) { status.textContent='Marquez au moins trois activités consultées et chargez le catalogue.'; return; }
    train.disabled = true;
    try {
      const response = await fetch('/api/federated/live/model');
      if (!response.ok) throw new Error('Modèle indisponible.');
      const model = await response.json(), n = model.types.length, index = new Map(model.types.map((t,i)=>[t,i]));
      const history = state.seen.map(id=>index.get(byId.get(id)?.category)).filter(i=>i !== undefined);
      if (history.length < 3) throw new Error('Trois activités valides sont nécessaires.');
      const weights = model.weights, gradient = weights.map(row=>row.map(()=>0));
      for (let pos=1; pos<history.length; pos++) {
        const x = Array(2*n+1).fill(0);
        for (const t of history.slice(0,pos)) x[t] += 1/pos;
        x[n+history[pos-1]]=1; x[2*n]=1;
        const logits = Array(n).fill(0);
        for (let i=0;i<x.length;i++) for (let j=0;j<n;j++) logits[j]+=x[i]*weights[i][j];
        const max = Math.max(...logits), exps=logits.map(v=>Math.exp(v-max)), sum=exps.reduce((a,b)=>a+b,0);
        for (let i=0;i<x.length;i++) for (let j=0;j<n;j++)
          gradient[i][j] += x[i]*(exps[j]/sum-Number(j===history[pos]))/(history.length-1);
      }
      const update = gradient.map(row=>row.map(v=>-.1*v));
      let client = localStorage.getItem(clientKey);
      if (!client) { client = crypto.randomUUID(); localStorage.setItem(clientKey,client); }
      const sent = await fetch('/api/federated/live/update', {method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({client,round:model.round,update})});
      const result = await sent.json();
      if (!sent.ok) throw new Error(typeof result.detail === 'string' ? result.detail : 'Contribution refusée.');
      consent.checked = false;
      status.textContent = result.completed ? 'Tour agrégé. Modèle actualisé.' : 'Contribution reçue · en attente des autres navigateurs.';
      liveModel = await (await fetch('/api/federated/live/model')).json();
      render();
    } catch (error) { status.textContent = error.message || 'Contribution impossible.'; }
    finally { train.disabled=false; }
  });
  async function refreshLiveModel() {
    if (!panel.open) return;
    try {
      const r = await fetch('/api/federated/live/model', {cache:'no-store'});
      if (!r.ok) return;
      const next = await r.json();
      if (!liveModel || next.round !== liveModel.round) { liveModel=next; render(); }
    } catch {}
  }
  setInterval(refreshLiveModel, 15000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refreshLiveModel(); });
  panel.addEventListener('toggle', () => { if (panel.open) load(); });
  if (panel.open) load();
  if (lab) EduRanking.refreshSettings();
  filter.addEventListener('change', render);
  window.addEventListener('edurec:settings', render);
  window.addEventListener('storage', render);
})();
