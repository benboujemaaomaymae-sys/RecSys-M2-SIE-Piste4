const quizBank = [
  [
    ['Quel apprentissage utilise des exemples étiquetés ?',['Supervisé','Non supervisé','Aucun'],0,'Les étiquettes fournissent la cible à prédire.'],
    ['Quel ensemble sert à estimer la généralisation ?',['Entraînement seul','Test','Les paramètres'],1,'Le test contient des exemples tenus à l’écart de l’entraînement.'],
    ['Que signifie surapprentissage ?',['Le modèle mémorise trop le train','Le modèle ne démarre pas','Les données sont triées'],0,'Un modèle peut mémoriser le train et mal généraliser.']
  ],
  [
    ['Quel mot déclare une classe ?',['class','for','return'],0,'Le mot class introduit une déclaration de classe.'],
    ['Quel type représente un entier en Java ?',['String','int','boolean'],1,'int représente un entier signé sur 32 bits.'],
    ['Quel mot renvoie une valeur depuis une méthode ?',['return','new','import'],0,'return termine la méthode et peut renvoyer une valeur.']
  ],
  [
    ['Quelle structure est une liste Python ?',['[1, 2, 3]','{1, 2, 3}','"123"'],0,'Les crochets créent une liste.'],
    ['Quel mot définit une fonction ?',['for','def','if'],1,'def introduit une fonction.'],
    ['Quelle fonction donne la longueur d’une liste ?',['len','range','print'],0,'len renvoie le nombre d’éléments.']
  ],
  [
    ['Quelle clé identifie une ligne ?',['Clé primaire','Clé étrangère'],0,'La clé primaire identifie chaque ligne de façon unique.'],
    ['Quelle commande lit les lignes ?',['DELETE','SELECT','INSERT'],1,'SELECT interroge les données.'],
    ['Quelle clause filtre les lignes ?',['ORDER BY','WHERE','GROUP BY'],1,'WHERE applique une condition aux lignes.']
  ]
];
quizBank.push(
  [
    ['La recherche dichotomique exige quelle liste ?', ['Triée','Non triée'],0,'La liste doit être triée.'],
    ['Quel est le coût de la recherche linéaire au pire ?', ['O(n)','O(log n)'],0,'Elle peut examiner tous les éléments.']
  ],
  [
    ['Quelle mesure est la valeur centrale d’une série triée ?', ['Médiane','Moyenne'],0,'La médiane partage la série triée.'],
    ['La moyenne de 2, 4 et 6 vaut ?', ['4','6'],0,'La somme 12 divisée par 3 vaut 4.']
  ],
  [
    ['Quel élément HTML représente un paragraphe ?', ['p','h1'],0,'p représente un paragraphe.'],
    ['Quel langage décrit la présentation ?', ['CSS','HTML seul'],0,'CSS définit les styles.']
  ]
);
function attachActivities(index, guided = false) {
  const root=document.getElementById('lesson');
  const section=document.createElement('section'); section.className='quiz-panel';
  const questions=guided ? alternativeQuiz[index] : quizBank[index]; let position=0, score=0, answered=false;
  function draw() {
    section.replaceChildren();
    const title=document.createElement('h3'); title.textContent='Quiz du cours'; section.append(title);
    const progress=document.createElement('progress'); progress.max=questions.length; progress.value=position;
    progress.setAttribute('aria-label','Progression du quiz'); section.append(progress);
    if(position===questions.length) {
      const result=document.createElement('p'); result.setAttribute('role','status');
      result.textContent='Quiz terminé · Score : '+score+' / '+questions.length;
      const percent=score/questions.length;
      const scoreKey='edurec.course.quiz-scores';
      let saved={};
      try{saved=JSON.parse(localStorage.getItem(scoreKey)||'{}')||{};}catch{}
      const previous=saved[courseMap[index].slug];
      saved[courseMap[index].slug]={score:percent,total:questions.length,correct:score,
        attempts:(previous?.attempts||0)+1,updatedAt:new Date().toISOString()};
      localStorage.setItem(scoreKey,JSON.stringify(saved));
      window.dispatchEvent(new CustomEvent('edurec:quiz-result',{detail:{slug:courseMap[index].slug,score:percent}}));
      window.EduStudy?.event('quiz',courseMap[index].module,score/questions.length);
      const retry=document.createElement('button'); retry.className='btn primary'; retry.textContent='Recommencer';
      retry.onclick=()=>{position=0;score=0;answered=false;draw();};
      section.append(result,retry); return;
    }
    const [question,options,correct,explanation]=questions[position];
    const count=document.createElement('p'); count.className='quiz-count';
    count.textContent='Question '+(position+1)+' sur '+questions.length; section.append(count);
    const form=document.createElement('form'), field=document.createElement('fieldset'), legend=document.createElement('legend');
    legend.textContent=question; field.append(legend);
    options.forEach((option,i)=>{
      const label=document.createElement('label'), input=document.createElement('input');
      input.type='radio';input.name='answer';input.value=i;input.required=true;
      label.append(input,document.createTextNode(' '+option));field.append(label);
    });
    const validate=document.createElement('button');validate.className='btn primary';validate.textContent='Valider la réponse';
    const feedback=document.createElement('p');feedback.setAttribute('role','status');
    const next=document.createElement('button');next.type='button';next.className='btn outline';next.hidden=true;
    next.textContent=position===questions.length-1?'Voir mon score':'Question suivante →';
    form.append(field,validate,feedback,next);
    form.onsubmit=e=>{
      e.preventDefault(); if(answered)return;
      answered=true;const selected=Number(new FormData(form).get('answer'));
      if(selected===correct)score++;
      feedback.textContent=(selected===correct?'Bonne réponse. ':'Réponse incorrecte. ')+explanation;
      feedback.className=selected===correct?'quiz-good':'quiz-review';
      field.disabled=true;validate.hidden=true;next.hidden=false;
    };
    next.onclick=()=>{position++;answered=false;draw();};
    section.append(form);
  }
  draw();root.append(section);
  const survey=document.createElement('form');survey.className='quiz-panel';
  const title=document.createElement('h3');title.textContent='Questionnaire de satisfaction';survey.append(title);
  const label=document.createElement('label');label.textContent='Comment trouvez-vous ce cours ? ';
  const select=document.createElement('select');
  ['Clair','À approfondir','Difficile'].forEach(v=>{const o=document.createElement('option');o.textContent=v;select.append(o);});
  label.append(select);const send=document.createElement('button');send.className='btn outline';send.textContent='Valider';
  const status=document.createElement('p');status.setAttribute('role','status');
  survey.append(label,send,status);survey.onsubmit=e=>{e.preventDefault();
    window.EduStudy?.event('satisfaction',courseMap[index].module,['Difficile','À approfondir','Clair'].indexOf(select.value)/2);
    status.textContent='Merci pour votre réponse : '+select.value+'.';};
  root.append(survey);
}

