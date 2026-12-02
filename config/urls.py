"""Root URL configuration: all routes live in the ``assignment`` app."""

from django.urls import include, path

urlpatterns = [
    path("", include("assignment.urls")),
]
