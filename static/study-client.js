// Participation facultative, distincte du profil local.
window.EduStudy = (() => {
  const key = 'edurec.study.participation';
  let model = null;
  function participation() {
    try { return JSON.parse(localStorage.getItem(key) || 'null'); } catch { return null; }
  }
  async function request(url, method = 'GET', body) {
    const r = await fetch(url, {method, headers: body ? {'Content-Type':'application/json'} : {},
      body: body ? JSON.stringify(body) : undefined});
    if (!r.ok) throw new Error('Service terrain indisponible');
    return r.json();
  }
  async function enroll(cohort) {
    const p = await request('/api/study/enroll','POST',{cohort,consent:true});
    localStorage.setItem(key,JSON.stringify(p));
    return p;
  }
  async function withdraw() {
    const p = participation();
    if (p) await request('/api/study/'+encodeURIComponent(p.id),'DELETE');
    localStorage.removeItem(key);
  }
  async function event(kind,module,score) {
    const p = participation();
    if (!p || localStorage.getItem('edurec.student.signedOut') === '1') return;
    try {
      await request('/api/study/event','POST',{id:p.id,kind,module,score:score ?? null});
    } catch {
      const status = document.getElementById('study-status');
      if (status) status.textContent = 'Une interaction n’a pas pu être envoyée.';
    }
  }
  request('/api/study/model').then(r => {
    model = r.model;
    window.dispatchEvent(new Event('edurec:study-model'));
  }).catch(()=>{});
  return {participation,enroll,withdraw,event,getModel:()=>model};
})();

// Hide the optional study when the server has not enabled it.
fetch('/api/study/availability').then(r => r.ok ? r.json() : null).then(status => {
  if (status?.enabled === false) {
    const fieldset = document.getElementById('study-fieldset');
    if (fieldset) fieldset.hidden = true;
  }
}).catch(() => {});
