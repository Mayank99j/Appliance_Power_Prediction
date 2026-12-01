"""
URL configuration for webapp project.
"""
from django.urls import path, include

urlpatterns = [
    path('', include('predictor.urls')),
]
