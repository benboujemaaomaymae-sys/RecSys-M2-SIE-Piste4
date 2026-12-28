function attachRating(index, title = lessons[index].title) {
  const key = 'edurec.course.ratings';
  let ratings = {};
  try { ratings = JSON.parse(localStorage.getItem(key) || '{}'); } catch {}
  const section = document.createElement('section');
  section.className = 'course-rating';
  const field = document.createElement('fieldset');
  const legend = document.createElement('legend'); legend.textContent = 'Évaluer ce cours';
  field.append(legend);
  const status = document.createElement('p'); status.setAttribute('role','status');
  const share = document.createElement('input'); share.type='checkbox';
  const consentKey='edurec.feedback.consent', idKey='edurec.feedback.id';
  share.checked=localStorage.getItem(consentKey)==='1';
  const shareLabel=document.createElement('label');
  shareLabel.append(share,document.createTextNode(' Partager mes prochaines notes avec EduRec sous un identifiant aléatoire pour mesurer les recommandations. Les totaux anonymes restent conservés.'));
  share.addEventListener('change', () => {
    if (share.checked) localStorage.setItem(consentKey,'1');
    else {
      const id=localStorage.getItem(idKey);
      if (id) fetch('/feedback/'+encodeURIComponent(id),{method:'DELETE',keepalive:true}).catch(()=>{});
      localStorage.removeItem(consentKey); localStorage.removeItem(idKey);
    }
  });
  const update = value => {
    ratings[title] = value;
    localStorage.setItem(key, JSON.stringify(ratings));
    status.textContent = 'Note enregistrée : '+value+'/5';
    if (localStorage.getItem(consentKey)==='1' && courseMap[index]) {
      let id=localStorage.getItem(idKey);
      if (!id) { id=crypto.randomUUID(); localStorage.setItem(idKey,id); }
      fetch('/feedback',{method:'POST',headers:{'Content-Type':'application/json'},keepalive:true,
        body:JSON.stringify({user_id:id,module:courseMap[index].module,rating:value,consent:true})
      }).then(r=>{if(!r.ok) throw new Error();}).catch(()=>{status.append(document.createTextNode(' · Partage indisponible.'));});
    }
    if (value <= 2) {
      const back = document.createElement('a');
      back.href = '/#recommandations';
      back.textContent = ' Voir mes nouvelles recommandations →';
      status.append(back);
    }
    field.querySelectorAll('.rating-star').forEach((el,i)=>el.classList.toggle('filled',i<value));
  };
  for (let n=1;n<=5;n++) {
    const label=document.createElement('label'); label.className='rating-star';
    label.classList.toggle('filled',n<=Number(ratings[title]||0));
    const input=document.createElement('input'); input.type='radio'; input.name='course-rating';
    input.value=n; input.checked=ratings[title]===n; input.setAttribute('aria-label',n+' étoile'+(n>1?'s':''));
    input.addEventListener('change',()=>update(n));
    const star=document.createElement('span'); star.textContent='★'; star.setAttribute('aria-hidden','true');
    label.append(input,star); field.append(label);
  }
  if (ratings[title]) status.textContent = 'Note enregistrée : '+ratings[title]+'/5';
  section.append(field,shareLabel,status); document.getElementById('lesson').append(section);
}
