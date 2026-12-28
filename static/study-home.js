(() => {
  const enroll = document.getElementById('study-enroll');
  const withdraw = document.getElementById('study-withdraw');
  const consent = document.getElementById('study-consent');
  const agreement = document.getElementById('study-agreement');
  const status = document.getElementById('study-status');
  function render() {
    const p = EduStudy.participation();
    enroll.hidden = agreement.hidden = !!p;
    withdraw.hidden = !p;
    status.textContent = p ? 'Participation active · groupe de classement '+p.arm+'.' : 'Participation inactive.';
  }
  enroll.onclick = async () => {
    if (!consent.checked) { status.textContent = 'Votre accord est nécessaire.'; return; }
    let profile;
    try { profile = JSON.parse(localStorage.getItem('edurec.student.profile')); } catch {}
    if (!profile || !['TN','TA'].includes(profile.cohort)) return;
    enroll.disabled = true;
    try {
      await EduStudy.enroll(profile.cohort); render();
      window.dispatchEvent(new Event('edurec:settings'));
    } catch { status.textContent = 'Inscription indisponible. Réessayez.'; }
    finally { enroll.disabled = false; }
  };
  withdraw.onclick = async () => {
    withdraw.disabled = true;
    try {
      await EduStudy.withdraw(); consent.checked = false; render();
      window.dispatchEvent(new Event('edurec:settings'));
    } catch { status.textContent = 'Retrait non confirmé. Réessayez avant d’effacer le profil.'; }
    finally { withdraw.disabled = false; }
  };
  const panel = document.getElementById('field-study');
  panel.hidden = true;
  fetch('/api/study/availability').then(r => r.json()).then(s => { panel.hidden = !s.enabled; }).catch(() => {});
  render();
})();
