#!/usr/bin/env python
# Authors: Shivam Raj, Tejas Nidhankar, Juhi Dixit (CPE 551 group project)
# Date: November 18, 2026
# Description: Django's command-line entry point: starts the backend server (runserver).
"""Django's command-line tool. Start the backend with:  python backend/manage.py runserver 8000"""
import os
import sys

if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)
