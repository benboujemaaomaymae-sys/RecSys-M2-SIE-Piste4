"""WSGI entry point for the PythonAnywhere demo."""
import os

os.environ["EDUREC_STUDY_ENABLED"] = "0"

from a2wsgi import ASGIMiddleware
from app import app

application = ASGIMiddleware(app)
