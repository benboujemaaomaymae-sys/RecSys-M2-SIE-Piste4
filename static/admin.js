const $ = s => document.querySelector(s);
async function refreshDashboard() {
  try {
    const response = await fetch('/api/admin/metrics');
    const data = await response.json();
    const offline = data.offline_benchmark;
    $('#model-version').textContent = data.model_version;
    $('#item-count').textContent = Number(data.aggregate_telemetry.feature_items).toLocaleString('fr-FR');
    const live = data.aggregate_telemetry;
    $('#api-latency').textContent = data.operations?.p95_ms == null ? '—' : `${data.operations.p95_ms} ms`;
    const op = data.operations;
    if (op) {
      $('#server-latency').textContent = op.samples ? `${op.p50_ms} / ${op.p95_ms} ms` : 'Aucune mesure';
      $('#server-errors').textContent = String(op.errors_5xx);
    }
    const total = Object.values(live.events).reduce((a,b)=>a+b,0);
    $('#event-total').textContent = total.toLocaleString('fr-FR');
    $('#terrain').textContent = data.terrain.status;
    $('#etl-status').textContent = data.pipeline.etl_status;
    $('#drift-status').textContent = data.pipeline.drift_status;
    $('#ab-status').textContent = data.pipeline.ab_status;
    $('#updated').textContent = new Date().toLocaleTimeString('fr-FR');
    if (offline) {
      $('#sample-size').textContent = `Split global temporel · ${offline.users_evaluated} profils`;
      const rows = [
        ['Popularité', offline.popularity_baseline, ''],
        ['Item-CF', offline.item_cf_baseline, ''],
        ['TF-IDF contenu', offline.tfidf_content_baseline, ''],
        ['Hybride local', offline.hybrid, ' highlight'],
      ];
      $('#quality-table').innerHTML = `<div class="metric-row header"><span>Modèle</span><b>P@10</b><b>R@10</b><b>nDCG</b><b>HR</b><b>MRR</b></div>${rows.map(([name,m,cls])=>`<div class="metric-row${cls}"><span>${name}</span><b>${m.precision.toFixed(3)}</b><b>${m.recall.toFixed(3)}</b><b>${m.ndcg.toFixed(3)}</b><b>${m.hit_rate.toFixed(3)}</b><b>${m.mrr.toFixed(3)}</b></div>`).join('')}`;
      $('#lambda-mmr').textContent = offline.lambda_mmr.toFixed(2);
      $('#coverage').textContent = `${(offline.hybrid_diversity.coverage*100).toFixed(1)}% / ${(offline.popularity_diversity.coverage*100).toFixed(1)}%`;
      $('#coverage-bar').style.width = `${Math.max(0,Math.min(100,offline.hybrid_diversity.coverage*100))}%`;
      $('#ild').textContent = `${offline.hybrid_diversity.ild_activity_type.toFixed(3)} / ${offline.popularity_diversity.ild_activity_type.toFixed(3)}`;
      $('#novelty').textContent = `${offline.hybrid_diversity.novelty_bits.toFixed(2)} / ${offline.popularity_diversity.novelty_bits.toFixed(2)} bits`;
      $('#category-parity').textContent = `${offline.hybrid_diversity.category_exposure_parity_ratio.toFixed(3)} / ${offline.popularity_diversity.category_exposure_parity_ratio.toFixed(3)}`;

    }
    const eventList = Object.entries(live.events);
    $('#event-list').innerHTML = eventList.length ? eventList.map(([name,count])=>`<div><span>${name.replaceAll('_',' ')}</span><b>${count}</b></div>`).join('') : '<span>Aucun événement agrégé reçu.</span>';
  } catch { $('#updated').textContent = 'API indisponible'; }
}
refreshDashboard();
setInterval(refreshDashboard, 5000);

const slider = $('#mmr-control');
slider.addEventListener('input', () => { $('#mmr-value').textContent = Number(slider.value).toFixed(2); });
fetch('/api/ranking/settings').then(r => r.json()).then(s => {
  $('#private-model').checked = s.use_private_model !== false;
  slider.value = s.lambda_mmr; $('#mmr-value').textContent = Number(s.lambda_mmr).toFixed(2);
}).catch(() => { $('#mmr-status').textContent = 'Réglage indisponible.'; });
$('#save-mmr').addEventListener('click', async () => {
  try {
    const r = await fetch('/api/ranking/settings', {method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({lambda_mmr:Number(slider.value),use_private_model:$('#private-model').checked})});
    if (!r.ok) throw new Error();
    $('#mmr-status').textContent = 'Réglage enregistré. Les classements seront actualisés.';
  } catch { $('#mmr-status').textContent = 'Enregistrement impossible.'; }
});
async function refreshExperiments() {
  try {
    const r = await fetch('/api/admin/experiments');
    if (!r.ok) return;
    const {federated:f, drift_reference:d} = await r.json();
    if (f?.results) {
      const pct = n => (100*n).toFixed(2) + ' %';
      $('#fed-accuracy').textContent = pct(f.fedavg_accuracy) + ' · ' + f.rounds + ' tours';
      $('#fed-baseline').textContent = pct(f.baseline_majority_accuracy);
      $('#dp-accuracy').textContent = pct(f.results.gaussian_client_dp.accuracy);
      $('#dp-epsilon').textContent = f.dp.epsilon_upper_bound + ' / ' + f.dp.delta;
    }
    if (d) $('#drift-reference').textContent = d.js_divergence_bits + ' bits · seuil ' + d.threshold_demo;
  } catch {}
}
refreshExperiments();

async function refreshFederatedStatus() {
  try {
    const r = await fetch('/api/federated/live/status');
    if (!r.ok) return;
    const s = await r.json();
    $('#live-fed-round').textContent = s.round + ' / ' + s.max_rounds;
    $('#live-epsilon').textContent = s.epsilon_conditional + ' / ' + s.delta + ' · borne conditionnelle';
    $('#live-fed-pending').textContent = s.participants_pending + ' / ' + s.slots;
  } catch {}
}
refreshFederatedStatus();
setInterval(refreshFederatedStatus, 5000);
