// Fonctions communes aux classements locaux. Aucun profil n'est envoyé.
window.EduRanking = (() => {
  let lambda = 0.72, usePrivate = true;
  async function refreshSettings() {
    try {
      const r = await fetch('/api/ranking/settings', {cache:'no-store'});
      if (!r.ok) return;
      const settings = await r.json(), n = Number(settings.lambda_mmr);
      const nextPrivate = settings.use_private_model !== false;
      if (Number.isFinite(n) && n >= 0 && n <= 1 && (n !== lambda || nextPrivate !== usePrivate)) {
        lambda = n; usePrivate = nextPrivate; window.dispatchEvent(new Event('edurec:settings'));
      }
    } catch {}
  }
  function mmr(items, k, similarity) {
    const selected = [], remaining = items.slice();
    while (selected.length < k && remaining.length) {
      let best = 0, bestScore = -Infinity;
      remaining.forEach((item, i) => {
        const redundancy = selected.reduce((m, prior) => Math.max(m, similarity(item, prior)), 0);
        const score = lambda * item.relevance - (1 - lambda) * redundancy;
        if (score > bestScore) { best = i; bestScore = score; }
      });
      selected.push(remaining.splice(best, 1)[0]);
    }
    return selected;
  }
  function switchScore(hasHistory, popularity, collaborative, content) {
    return hasHistory ? .66 * collaborative + .22 * content + .12 * popularity : popularity;
  }
  return {mmr, switchScore, refreshSettings, getLambda: () => lambda, usePrivate: () => usePrivate};
})();

document.addEventListener('visibilitychange', () => { if (!document.hidden) EduRanking.refreshSettings(); });
setInterval(() => { if (!document.hidden) EduRanking.refreshSettings(); }, 15000);
