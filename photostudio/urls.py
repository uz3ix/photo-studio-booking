"""Корневой уровень маршрутов."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("homepage.urls")),
    path("studios/", include("studios.urls")),
    path("bookings/", include("bookings.urls")),
    path("users/", include("users.urls")),
]
