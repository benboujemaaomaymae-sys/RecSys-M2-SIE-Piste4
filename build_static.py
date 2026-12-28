"""Construit une démonstration statique EduRec sans serveur FastAPI."""
from pathlib import Path
import html
import json
import shutil

root = Path(__file__).resolve().parent
out = root / "dist"
out.mkdir(exist_ok=True)
target = out / "static"
target.mkdir(exist_ok=True)
data = out / "data"
data.mkdir(exist_ok=True)

files = ["site.css", "home.css", "student-home.css", "student-entry.css",
         "courses.css", "course-map.js", "course-options.js", "student-entry.js",
         "ranking.js", "alternatives.js", "course-suggestions.js", "courses.html",
         "courses.js", "course-activities.js", "course-rating.js"]
for name in files:
    text = (root / "static" / name).read_text(encoding="utf-8-sig")
    text = text.replace("/api/course-signals", "/data/course_signals.json")
    text = text.replace("/api/ranking/settings", "/data/ranking-settings.json")
    if name == "course-rating.js":
        text = text.replace("section.append(field,shareLabel,status)", "section.append(field,status)")
        text = text.replace("if (localStorage.getItem(consentKey)==='1' && courseMap[index])",
                            "if (false && courseMap[index])")
    (target / name).write_text(text, encoding="utf-8")

(target / "study-client.js").write_text("""window.EduStudy = {
  participation: () => null, getModel: () => null,
  event: async () => {}, withdraw: async () => {}
};""", encoding="utf-8")
(target / "study-home.js").write_text(
    "document.getElementById('field-study').hidden = true;", encoding="utf-8")
home = (root / "static/index.html").read_text(encoding="utf-8-sig")
home = home.replace("Votre profil reste dans votre navigateur.",
                    "Version statique · profil et notes conservés dans ce navigateur.")
start = home.find('<fieldset id="study-fieldset">')
if start >= 0:
    end = home.find('</fieldset>', start)
    if end < 0:
        raise RuntimeError("Bloc de consentement facultatif mal formé.")
    home = home[:start] + home[end + len('</fieldset>'):]
(out / "index.html").write_text(home, encoding="utf-8")
shutil.copy2(root / "data/processed/course_signals.json", data / "course_signals.json")
(data / "ranking-settings.json").write_text(
    json.dumps({"lambda_mmr": 0.72, "use_private_model": False}), encoding="utf-8")

evaluation = json.loads((root / "reports/generated/evaluation.json").read_text(encoding="utf-8"))
rows = []
for label, key in [("Popularité", "popularity_baseline"), ("Item-CF", "item_cf_baseline"),
                   ("TF-IDF", "tfidf_content_baseline"), ("Hybride", "hybrid")]:
    metric = evaluation.get(key, {})
    value = metric.get("ndcg")
    if isinstance(value, (int, float)):
        rows.append("<tr><td>" + html.escape(label) + "</td><td>" + f"{value:.3f}" + "</td></tr>")
admin = out / "admin"
admin.mkdir(exist_ok=True)
(admin / "index.html").write_text("""<!doctype html><html lang="fr"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>EduRec — résultats hors ligne</title><link rel="stylesheet" href="/static/site.css">
<link rel="stylesheet" href="/static/student-home.css"></head><body>
<header class="topbar"><a class="brand" href="/"><span class="brandmark">E</span><span>EduRec</span></a>
<nav><a href="/">Espace étudiant</a></nav></header><main class="student-home">
<section class="student-block"><div class="eyebrow">RÉSULTATS OULAD</div>
<h1>Évaluation hors ligne</h1><p>Résultats du benchmark fourni avec le projet.
Cette version statique ne collecte pas d’étude terrain et ne réentraîne pas de modèle.</p>
<table><thead><tr><th>Modèle</th><th>nDCG</th></tr></thead><tbody>""" +
    "".join(rows) + """</tbody></table></section></main></body></html>""", encoding="utf-8")
print("Version statique prête dans dist/")

