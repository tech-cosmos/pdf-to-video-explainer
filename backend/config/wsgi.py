# Authors: Shivam Raj, Tejas Nidhankar, Juhi Dixit (CPE 551 group project)
# Date: November 18, 2026
# Description: WSGI entry point a web server uses to run the backend.
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
application = get_wsgi_application()
