"""
URL configuration for predictor app.
"""
from django.urls import path
from predictor import views

urlpatterns = [
    path("", views.index, name="index"),
    path("api/health/", views.api_health, name="api_health"),
    path("api/meta/", views.api_meta, name="api_meta"),
    path("api/template/", views.api_template, name="api_template"),
    path("api/sample/", views.api_sample, name="api_sample"),
    path("api/comparison/", views.api_comparison, name="api_comparison"),
    path("api/predict/", views.api_predict, name="api_predict"),
]
