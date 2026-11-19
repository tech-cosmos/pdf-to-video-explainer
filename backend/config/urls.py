# Authors: Shivam Raj, Tejas Nidhankar, Juhi Dixit (CPE 551 group project)
# Date: November 18, 2026
# Description: Top-level URL routes: sends /api/ requests to the explainer app.
from django.urls import include, path

urlpatterns = [path("api/", include("explainer.urls"))]
