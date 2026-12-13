from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.conf import settings
from django.core.management import call_command
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from bookings.models import Booking
from studios.models import Studio


def test_legacy_import_keeps_studio_urls_and_client_links(guest_client):
    Booking.objects.all().delete()
    get_user_model().objects.all().delete()
    Studio.objects.all().delete()
    call_command("import_legacy_sqlite", source=settings.SQLITE_DB_PATH)

    studios = Studio.objects.all()
    assert studios.count() == 3
    assert len({studio.slug for studio in studios if studio.slug}) == 3
    for studio in studios:
        assert guest_client.get(studio.get_absolute_url()).status_code == 200
    bookings = Booking.objects.select_related("user")
    assert bookings.count() == 2
    assert all(not booking.user.has_usable_password() for booking in bookings)


def test_owner_manager_and_guest_access(guest_client):
    User = get_user_model()
    user = User.objects.get(username="ivan")
    other = User.objects.create_user(username="other")
    owned = Booking.objects.get(pk=1)
    foreign_booking = Booking.objects.create(
        studio=owned.studio, user=other, booking_date=owned.booking_date,
        start_hour=9, end_hour=10, total_price=1000,
    )
    list_url = reverse("bookings:list")
    detail = reverse("bookings:detail", args=[foreign_booking.pk])
    edit = reverse("bookings:edit", args=[foreign_booking.pk])
    cancel = reverse("bookings:cancel", args=[foreign_booking.pk])
    public = ("/", "/studios/", "/bookings/statistics/")
    for path in public:
        assert guest_client.get(path).status_code == 200
    for path in (list_url, detail, edit, reverse("bookings:create")):
        assert guest_client.get(path).url.startswith(reverse("users:login"))
    assert guest_client.post(cancel).url.startswith(reverse("users:login"))

    guest_client.force_login(user)
    for path in public:
        assert guest_client.get(path).status_code == 200
    assert detail not in guest_client.get(list_url).content.decode()
    assert guest_client.get(detail).status_code == 404
    assert guest_client.get(edit).status_code == 404
    assert guest_client.post(edit).status_code == 404
    assert guest_client.post(cancel).status_code == 404
    foreign_booking.refresh_from_db()
    assert foreign_booking.status == Booking.Status.ACTIVE

    other_client = Client()
    other_client.force_login(other)
    assert detail in other_client.get(list_url).content.decode()
    assert other_client.get("/bookings/1/").status_code == 404
    assert other_client.get(cancel).status_code == 405

    permission = Permission.objects.get(
        content_type__app_label="bookings", codename="view_booking",
    )
    user.user_permissions.add(permission)
    assert User.objects.get(pk=user.pk).has_perm("bookings.view_booking")
    assert guest_client.get(detail).status_code == 200
    assert guest_client.get(edit).status_code == 404
    user.user_permissions.remove(permission)
    assert guest_client.get(detail).status_code == 404

    call_command("setup_booking_managers", username=user.username)
    assert "Менеджер" in guest_client.get(list_url).content.decode()
    assert detail in guest_client.get(list_url).content.decode()
    assert guest_client.get(edit).status_code == 200
    assert guest_client.post(cancel).url == detail
    foreign_booking.refresh_from_db()
    assert foreign_booking.status == Booking.Status.CANCELLED


def test_create_edit_validation_and_pagination(web_client):
    owned = Booking.objects.get(pk=1)
    other = get_user_model().objects.create_user(username="other")
    day = timezone.localdate() + timedelta(days=7)
    data = {
        "studio": owned.studio_id, "user": other.pk,
        "booking_date": day.isoformat(), "start_hour": 9, "end_hour": 10,
    }
    create_url = reverse("bookings:create")
    assert "name=\"user\"" not in web_client.get(create_url).content.decode()
    assert web_client.post(create_url, {
        **data, "booking_date": "2020-01-01",
    }).status_code == 200
    assert web_client.post(create_url, {
        **data, "start_hour": 12, "end_hour": 11,
    }).status_code == 200
    assert web_client.post(create_url, data).status_code == 302
    booking = Booking.objects.get(booking_date=day)
    assert booking.user_id == owned.user_id and booking.total_price == 1000
    conflict = web_client.post(create_url, data)
    assert "Выбранное время уже занято" in conflict.content.decode()
    edit_url = reverse("bookings:edit", args=[booking.pk])
    assert day.isoformat() in web_client.get(edit_url).content.decode()
    assert web_client.post(edit_url, data).status_code == 302
    for hour in range(10, 15):
        assert web_client.post(create_url, {
            **data, "start_hour": hour, "end_hour": hour + 1,
        }).status_code == 302
    query = f"date={day.isoformat()}&studio={owned.studio_id}&sort=price"
    url = f"{reverse('bookings:list')}?{query}"
    html = web_client.get(url).content.decode()
    assert "Найдено: 6" in html
    assert query.replace("&", "&amp;") + "&amp;page=2" in html
    second_page = web_client.get(url + "&page=2").content.decode()
    assert "Страница 2 из 2" in second_page
