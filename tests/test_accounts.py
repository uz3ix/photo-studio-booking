import re
from urllib.parse import urlsplit

from django.contrib.auth import get_user_model
from django.test import override_settings
from django.urls import reverse


def test_registration_login_profile_and_logout(guest_client):
    User = get_user_model()
    password = "Create.a-long-pass!246"
    registration = {
        "username": "anna", "name": "Анна", "email": "anna@example.com",
        "password1": password, "password2": password,
    }
    url = reverse("users:register")
    assert guest_client.post(url, {
        **registration, "password2": "different",
    }).status_code == 200
    assert not User.objects.filter(username="anna").exists()
    response = guest_client.post(url, registration, follow=True)
    assert response.redirect_chain == [(reverse("users:register_done"), 302)]
    assert "Регистрация завершена" in response.content.decode()
    assert guest_client.post(url, registration).status_code == 200

    profile_url = reverse("users:profile")
    login_url = reverse("users:login")
    redirect_url = f"{login_url}?next={profile_url}"
    assert guest_client.get(profile_url).url == redirect_url
    assert guest_client.post(login_url, {
        "username": "anna", "password": "wrong",
    }).status_code == 200
    assert guest_client.post(login_url, {
        "username": "anna", "password": password, "next": profile_url,
    }).url == profile_url
    response = guest_client.post(profile_url, {
        "username": "new-login", "name": "Новое имя",
        "email": "other@example.com",
    }, follow=True)
    user = User.objects.get(username="anna")
    assert user.name == "Новое имя"
    assert user.email == "other@example.com"
    assert user.password != password and user.check_password(password)
    assert "Выйти" in response.content.decode()
    assert guest_client.get(reverse("users:logout")).status_code == 405
    assert guest_client.post(reverse("users:logout")).url == "/"
    assert guest_client.get(profile_url).status_code == 302


def test_password_change_and_file_reset(web_client, tmp_path):
    user = get_user_model().objects.get(username="ivan")
    user.email = "ivan@example.com"
    user.save(update_fields=["email"])
    new_password = "Changed.a-long-pass!629"
    response = web_client.post(reverse("users:password_change"), {
        "old_password": "hidden-password",
        "new_password1": new_password,
        "new_password2": new_password,
    })
    assert response.url == reverse("users:password_change_done")
    assert web_client.get(reverse("users:profile")).status_code == 200
    web_client.logout()

    outbox = tmp_path / "sent_emails"
    reset_url = reverse("users:password_reset")
    with override_settings(EMAIL_FILE_PATH=outbox):
        unknown = web_client.post(reset_url, {"email": "none@example.com"})
        response = web_client.post(reset_url, {"email": user.email})
    assert unknown.url == response.url == reverse("users:password_reset_done")
    (message,) = outbox.iterdir()
    link = re.search(rb"http://testserver/users/password-reset/[^\s]+",
                     message.read_bytes())
    reset_path = urlsplit(link.group().decode()).path
    confirm_url = web_client.get(reset_path).url
    final_password = "Recovered.a-long-pass!874"
    response = web_client.post(confirm_url, {
        "new_password1": final_password, "new_password2": final_password,
    })
    assert response.url == reverse("users:password_reset_complete")
    assert web_client.login(username=user.username, password=final_password)
    assert "Ссылка недействительна" in (
        web_client.get(reset_path).content.decode()
    )
