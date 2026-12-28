(() => {
 const protocol=document.getElementById('calendar-protocol'), results=document.getElementById('calendar-results'), drift=document.getElementById('feedback-drift');
 async function load() {
  try {
   const r=await fetch('/api/admin/experiments'); if(!r.ok) throw new Error();
   const {calendar:c}=await r.json();
   if (!c) {protocol.textContent='Évaluation à exécuter.';return;}
   protocol.textContent=c.train_before+' · validation avant '+c.validation_before+' · '+c.test_users+' profils testés';
   const table=document.createElement('table');table.className='course-map-table';
   const head=document.createElement('tr');
   for(const x of ['Modèle','P@10','R@10','nDCG@10']){const th=document.createElement('th');th.textContent=x;head.append(th);}
   table.append(head);
   for(const [name,m] of Object.entries(c.metrics)){
    const row=document.createElement('tr');
    for(const v of [name,m.precision.toFixed(3),m.recall.toFixed(3),m.ndcg.toFixed(3)]){const td=document.createElement('td');td.textContent=v;row.append(td);}
    table.append(row);
   }
   results.replaceChildren(table);
  } catch {protocol.textContent='Évaluation indisponible.';}
 }
 async function monitor() {
  try {
   const r=await fetch('/api/admin/feedback-monitor');if(!r.ok) throw new Error();
   const d=await r.json();drift.textContent=d.events+' retours · '+d.status+(d.js_bits===null?'':' · JS '+d.js_bits+' bits');
  } catch {drift.textContent='Suivi indisponible.';}
 }
 load();monitor();setInterval(monitor,10000);
})();
