from django.urls import path

from . import views

urlpatterns = [
    path("health", views.health),
    path("projects", views.projects),                                         # GET list, POST new (PDF upload)
    path("projects/<str:project_id>", views.project),                         # GET one, DELETE
    path("projects/<str:project_id>/storyboard", views.storyboard),           # PUT edited scenes
    path("projects/<str:project_id>/render", views.render),                   # POST: send to Cutscene
    path("projects/<str:project_id>/render/<str:job_id>", views.render_status),  # GET: poll the render
    path("cutscene/sign-in", views.sign_in),                                  # POST: start browser sign-in
    path("cutscene/sign-in/check", views.sign_in_check),                      # POST: finish it
]
