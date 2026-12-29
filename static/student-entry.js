const entryKey = 'edurec.student.profile';
const gate = document.getElementById('student-entry');
const home = document.querySelector('.student-home');
const form = document.getElementById('student-entry-form');
function showStudent(profile) {
  gate.hidden = !!profile;
  home.hidden = !profile;
  document.getElementById('student-name').textContent = profile ? 'Bonjour, étudiant' : '';
}
let saved = null;
try { saved = JSON.parse(localStorage.getItem(entryKey)); } catch {}
if (!saved || !saved.name || !['TN','TA'].includes(saved.cohort) || saved.consent !== true || !Array.isArray(saved.subjects) || !saved.subjects.length || saved.subjects.some(x => !courseMap.some(c => c.title === x))) saved = null;
const signedOutKey = 'edurec.student.signedOut';
const login = document.getElementById('student-login');
const loginForm = document.getElementById('student-login-form');
const params = new URLSearchParams(location.search);
const legacy = !!saved && saved.identifierType !== 'cne';
const migrating = !!saved && params.get('inscription') !== '1' && (legacy || saved.subjects.length < 3 || saved.subjects.length > 5);
function refreshSession() {
  const signedOut = localStorage.getItem(signedOutKey) === '1';
  const registration = params.get('inscription') === '1';
  const needsLogin = !registration && (params.get('connexion') === '1' || (signedOut && !!saved));
  showStudent(signedOut || needsLogin || registration ? null : saved);
  gate.hidden = needsLogin || (!!saved && !signedOut && !registration);
  login.hidden = !needsLogin;
  if (migrating && !signedOut && !needsLogin && !registration) {
    gate.hidden = false; home.hidden = true;
  }
}
refreshSession();
if (migrating) {
  const name = document.getElementById('student-display');
  name.value = legacy ? '' : saved.name; name.readOnly = !legacy;
  document.getElementById('student-cohort').value = saved.cohort;
  document.getElementById('student-consent').checked = true;
  form.querySelectorAll('input[name="subject"]').forEach(input => input.checked = saved.subjects.includes(input.value));
  document.getElementById('entry-error').textContent = legacy ? 'Renseignez votre CNE pour mettre à jour votre profil.' : 'Complétez votre profil avec 3 à 5 cours.';
}
form.addEventListener('change', event => {
  if (!event.target.matches('input[name="subject"]')) return;
  const count = form.querySelectorAll('input[name="subject"]:checked').length;
  if (count > 5 && event.target.checked) event.target.checked = false;
  document.getElementById('entry-error').textContent = count > 5 ? 'Choisissez au maximum 5 cours.' : '';
});
loginForm.addEventListener('submit', event => {
  event.preventDefault();
  const name = document.getElementById('login-name').value.trim();
  if (!saved || name.toLocaleLowerCase() !== saved.name.trim().toLocaleLowerCase()) {
    document.getElementById('login-error').textContent = 'Aucun profil correspondant sur cet appareil. Vous pouvez créer votre profil ci-dessous.';
    return;
  }
  localStorage.removeItem(signedOutKey);
  history.replaceState({}, '', '/');
  location.reload();
});
const nameInput = document.getElementById('student-display');
const nameStatus = document.getElementById('name-status');
function checkExistingName() {
  const same = saved && nameInput.value.trim().toLocaleLowerCase() === saved.name.trim().toLocaleLowerCase();
  nameStatus.replaceChildren();
  if (same) {
    const link = document.createElement('a');
    link.href = '/?connexion=1';
    link.textContent = ' S’identifier';
    nameStatus.append(document.createTextNode('Ce profil existe déjà sur cet appareil.'), link);
  }
}
nameInput.addEventListener('input', checkExistingName);
form.addEventListener('submit', async event => {
  event.preventDefault();
  const name = document.getElementById('student-display').value.trim();
  const cohort = document.getElementById('student-cohort').value;
  const subjects = [...form.querySelectorAll('input[name="subject"]:checked')].map(x => x.value);
  const consent = document.getElementById('student-consent').checked;
  const studyConsent = document.getElementById('study-consent')?.checked === true;
  if (!name || !cohort || subjects.length < 3 || subjects.length > 5 || !consent) {
    document.getElementById('entry-error').textContent = 'Renseignez votre CNE, votre cohorte, 3 à 5 cours et votre accord local.';
    return;
  }
  if (saved && !migrating && saved.name.trim().toLocaleLowerCase() === name.toLocaleLowerCase()) {
    const error = document.getElementById('entry-error');
    const link = document.createElement('a');
    link.href = '/?connexion=1';
    link.textContent = ' S’identifier';
    error.replaceChildren(document.createTextNode('Ce profil existe déjà sur cet appareil.'), link);
    return;
  }
  if (saved && !legacy && saved.name.trim().toLocaleLowerCase() !== name.toLocaleLowerCase()) {
    if (!confirm('Un profil existe déjà sur cet appareil. Le remplacer effacera ses données locales. Continuer ?')) return;
    try { await window.EduStudy?.withdraw(); }
    catch { document.getElementById('entry-error').textContent = 'Retrait terrain non confirmé. Réessayez.'; return; }
    for (const storage of [localStorage, sessionStorage]) {
      const keys = [];
      for (let i = 0; i < storage.length; i++) {
        const key = storage.key(i);
        if (key && key.startsWith('edurec.')) keys.push(key);
      }
      keys.forEach(key => storage.removeItem(key));
    }
  }
  const profile = {name,identifierType:'cne',cohort,subjects,consent};
  localStorage.setItem(entryKey,JSON.stringify(profile));
  localStorage.removeItem(signedOutKey);
  if (studyConsent) {
    try {
      await window.EduStudy.enroll(cohort);
    } catch {
      alert('Votre profil local est créé, mais votre inscription facultative à l’étude n’a pas été confirmée. Vous pourrez réessayer plus tard.');
    }
  }
  history.replaceState({}, '', '/');
  location.reload();
});
document.getElementById('leave-student').onclick = () => {
  localStorage.setItem(signedOutKey, '1');
  history.replaceState({}, '', '/');
  location.reload();
};
document.getElementById('erase-student').onclick = async () => {
  if (!confirm('Effacer définitivement toutes les données locales EduRec de ce profil sur cet appareil ?')) return;
  try { await window.EduStudy?.withdraw(); }
  catch { alert('Le retrait des données terrain n’a pas été confirmé. Réessayez avant d’effacer le profil.'); return; }
  const feedbackId=localStorage.getItem('edurec.feedback.id');
  if (feedbackId) fetch('/feedback/'+encodeURIComponent(feedbackId),{method:'DELETE',keepalive:true}).catch(()=>{});
  // Supprimer toutes les clés EduRec, y compris les anciennes versions du profil.
  for (const storage of [localStorage, sessionStorage]) {
    const keys = [];
    for (let i = 0; i < storage.length; i++) {
      const key = storage.key(i);
      if (key && key.startsWith('edurec.')) keys.push(key);
    }
    keys.forEach(key => storage.removeItem(key));
  }
  form.reset();
  history.replaceState({}, '', '/?profil=efface');
  location.reload();
};
window.addEventListener('storage', event => {
  if (event.key === signedOutKey || event.key === entryKey || event.key === null) location.reload();
});


window.addEventListener('pageshow', event => {
  if (event.persisted) location.reload();
});
if (new URLSearchParams(location.search).get('profil') === 'efface') {
  document.getElementById('entry-error').textContent = 'Profil effacé. Vous pouvez commencer un nouveau parcours.';
  history.replaceState({}, '', '/');
}


