(() => {
  const root = document.getElementById('study-metrics');
  const button = document.getElementById('study-etl');
  function line(label,value) {
    const row=document.createElement('div'); row.className='wide-metric';
    const l=document.createElement('span'), r=document.createElement('b');
    l.textContent=label; r.textContent=value; row.append(l,r); root.append(row);
  }
  const percent = x => x == null ? 'Effectif insuffisant' : (100*x).toFixed(1)+' %';
  async function refresh() {
    try {
      const r=await fetch('/api/admin/study'); if(!r.ok) throw new Error();
      const s=await r.json(); root.replaceChildren();
      line('Participations consenties · cible 20–30',s.participants);
      line('Interactions distinctes · cible 150–250',s.events);
      for (const cohort of ['TN','TA']) line('Cohorte déclarée '+cohort,
        s.cohorts.filter(c=>c.cohort===cohort).reduce((n,c)=>n+c.participants,0));
      for (const arm of ['A','B']) {
        const a=s.arms[arm]; line('Groupe '+arm+' · participations',a.participants);
        for (const [k,label] of [['completion','Complétion'],['quiz','Quiz'],['satisfaction','Satisfaction']])
          line(label+' · '+arm,percent(a.metrics[k].mean)+' (n='+a.metrics[k].n+')');
      }
      for (const [k,v] of Object.entries(s.comparisons))
        line('Écart B − A · '+k,v ? (100*v.difference_B_minus_A).toFixed(1)+' points · p Welch '+(v.welch_p?.toFixed(3) ?? '—') : 'Effectif insuffisant');
      line('Dérive des modules · JS sur 7 jours / 7 jours',s.drift_js == null ? 'Données insuffisantes' : s.drift_js.toFixed(3)+' bits');
      line('ETL',s.etl.status);
      if (s.etl.validation_mae != null) line('Erreur absolue de validation',s.etl.validation_mae.toFixed(3));
      line('Modèle terrain',s.model ? 'Publié' : 'En attente');
    } catch { root.textContent='Suivi terrain indisponible.'; }
  }
  button.onclick=async () => {
    button.disabled=true;
    try { const r=await fetch('/api/admin/study/etl',{method:'POST'}); if(!r.ok) throw new Error(); await refresh(); }
    catch { root.textContent='Exécution ETL non confirmée.'; }
    finally {button.disabled=false;}
  };
  refresh(); setInterval(refresh,5000);
})();
