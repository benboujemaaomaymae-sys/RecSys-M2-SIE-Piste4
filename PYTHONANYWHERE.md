# EduRec sur PythonAnywhere

Déploiement de démonstration avec un compte PythonAnywhere et une application Web WSGI. L'étude terrain est désactivée dans cet adaptateur. Les profils et quiz restent locaux dans le navigateur. Le serveur WSGI ne lance pas la boucle ETL de FastAPI.

## 1. Console Bash

Créer un compte sur https://www.pythonanywhere.com/ puis ouvrir Consoles > Bash. Exécuter :

```bash
git clone https://github.com/benboujemaaomaymae-sys/RecSys-M2-SIE-Piste4.git
cd RecSys-M2-SIE-Piste4
python3.11 -m venv ~/edurec-venv
source ~/edurec-venv/bin/activate
pip install -r requirements-pythonanywhere.txt
python unpack_assets.py
```

Si Python 3.11 n'est pas proposé, choisir une version disponible et utiliser la même version dans l'onglet Web.

## 2. Web

Dans Web > Add a new web app, choisir Manual configuration, puis la version Python utilisée. Dans Virtualenv, saisir `/home/VOTRE_NOM/edurec-venv`.

Ouvrir le fichier WSGI indiqué dans l'onglet Web et remplacer son contenu par :

```python
import sys
project = '/home/VOTRE_NOM/RecSys-M2-SIE-Piste4'
if project not in sys.path:
    sys.path.insert(0, project)
from pythonanywhere_wsgi import application
```

Remplacer VOTRE_NOM par votre nom d'utilisateur PythonAnywhere dans les deux chemins. Cliquer sur Reload. L'adresse affichée en haut de Web est le lien à partager avec la classe.

## 3. Mise à jour

Dans la console Bash, depuis le dossier du projet :

```bash
git pull
source ~/edurec-venv/bin/activate
pip install -r requirements-pythonanywhere.txt
python unpack_assets.py
```

Puis cliquer sur Reload dans Web. Si une erreur apparaît, consulter le journal d'erreurs de l'onglet Web.
