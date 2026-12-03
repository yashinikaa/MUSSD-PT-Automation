from django.urls import path
from . import views

urlpatterns = [
    path(
        "programme/<int:programme_id>/run/",
        views.run_pt_analysis,
        name="run_pt_analysis"
    ),
]