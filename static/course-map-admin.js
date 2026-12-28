(() => {
  const body=document.getElementById('course-map-rows');
  if (!body) return;
  for (const course of [...courseMap].sort((a,b)=>a.module.localeCompare(b.module))) {
    const row=document.createElement('tr'), code=document.createElement('td'), title=document.createElement('td');
    code.textContent=course.module; title.textContent=course.title;
    row.append(code,title); body.append(row);
  }
})();
