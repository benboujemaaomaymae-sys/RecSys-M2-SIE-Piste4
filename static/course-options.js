(() => {
  const choices = document.getElementById('subject-options');
  const catalog = document.getElementById('course-catalog-grid');
  for (const course of courseMap) {
    if (choices) {
      const label = document.createElement('label'), input = document.createElement('input');
      input.type='checkbox'; input.name='subject'; input.value=course.title;
      label.append(input,document.createTextNode(' '+course.title)); choices.append(label);
    }
    if (catalog) {
      const a=document.createElement('a'), title=document.createElement('b'), desc=document.createElement('span'), link=document.createElement('strong');
      a.href='/static/courses.html?cours='+course.slug;
      title.textContent=course.title; desc.textContent=course.description + ' · Repère OULAD ' + course.module; link.textContent='Lire le cours →';
      a.append(title,desc,link); catalog.append(a);
    }
  }
})();
