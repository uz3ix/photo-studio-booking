from django.contrib.auth import views as auth
from django.urls import path, reverse_lazy
from django.views.generic import TemplateView

from .forms import LoginForm
from .views import ProfileUpdateView, RegisterView


app_name = "users"
urlpatterns = [
    path("login/", auth.LoginView.as_view(
        authentication_form=LoginForm,
    ), name="login"),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("register/", RegisterView.as_view(), name="register"),
    path("register/done/", TemplateView.as_view(
        template_name="registration/register_done.html",
    ), name="register_done"),
    path("profile/", ProfileUpdateView.as_view(), name="profile"),
    path("password-change/", auth.PasswordChangeView.as_view(
        success_url=reverse_lazy("users:password_change_done"),
    ), name="password_change"),
    path("password-change/done/", auth.PasswordChangeDoneView.as_view(),
         name="password_change_done"),
    path("password-reset/", auth.PasswordResetView.as_view(
        success_url=reverse_lazy("users:password_reset_done"),
    ), name="password_reset"),
    path("password-reset/done/", auth.PasswordResetDoneView.as_view(),
         name="password_reset_done"),
    path("password-reset/complete/", auth.PasswordResetCompleteView.as_view(),
         name="password_reset_complete"),
    path("password-reset/<uidb64>/<token>/",
         auth.PasswordResetConfirmView.as_view(
             success_url=reverse_lazy("users:password_reset_complete"),
         ), name="password_reset_confirm"),
]
