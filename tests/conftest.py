"""Makes the backend importable and sets Django up, so tests run with a plain `pytest`."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ.pop("MONGODB_URI", None)  # tests use the in-memory store

import django  # noqa: E402

django.setup()
