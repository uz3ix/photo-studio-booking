from django.urls import path

from . import views

app_name = "studios"

urlpatterns = [
    path("", views.studios, name="list"),
    path("available/", views.available_studios, name="available"),
    path("by-slug/<slug:slug>/", views.StudioDetailView.as_view(),
         name="slug-detail"),
    path("<int:studio_id>/", views.StudioDetailView.as_view(), name="detail"),
]
