# Authors: Shivam Raj, Tejas Nidhankar, Juhi Dixit (CPE 551 group project)
# Date: November 18, 2026
# Description: Django settings for the backend: JSON API only (no ORM), the sample PDF and key-terms files.
"""Django settings for the PDF-to-Video Explainer backend.

The backend is a small JSON API: it reads the PDF, builds the storyboard, keeps projects in MongoDB and talks to
Cutscene. It has no Django database, admin or login, so the settings are short.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent  # backend/
REPO_DIR = BASE_DIR.parent

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-not-secret")
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "testserver"]

INSTALLED_APPS = ["explainer"]
MIDDLEWARE = ["django.middleware.common.CommonMiddleware"]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
DATABASES = {}  # projects live in MongoDB (explainer/storage.py), not in Django's ORM

FILE_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024
USE_TZ = True

SAMPLE_PDF = REPO_DIR / "samples" / "openstax_concepts_of_biology_ch5.pdf"
SAMPLE_TERMS = REPO_DIR / "samples" / "openstax_key_terms_ch5_full.csv"
SAMPLE_SOURCE = "OpenStax, Concepts of Biology, Chapter 5 (CC BY 4.0)"
