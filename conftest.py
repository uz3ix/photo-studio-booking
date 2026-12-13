"""Изолированные Django-данные для HTTP-проверок."""
import os

import django
import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connections
from django.test import Client

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "photostudio.settings")
django.setup()

from bookings.models import Booking  # noqa: E402
from studios.models import Studio  # noqa: E402


@pytest.fixture
def guest_client(tmp_path):
    """Каждый HTTP-тест использует собственную временную ORM-базу."""
    connection = connections["default"]
    original_name = connection.settings_dict["NAME"]
    connection.close()
    connection.settings_dict["NAME"] = tmp_path / "test.sqlite3"
    try:
        call_command("migrate", verbosity=0, interactive=False)
        studio = Studio.objects.create(
            id=1, name="Свет <script>alert(1)</script>",
            area=50, price_per_hour=1000,
        )
        user = get_user_model().objects.create_user(
            id=1, username="ivan", password="hidden-password",
        )
        Booking.objects.create(
            id=1, studio=studio, user=user, booking_date="2026-10-03",
            start_hour=14, end_hour=16, total_price=2000,
        )
        Booking.objects.create(
            id=2, studio=studio, user=user, booking_date="2026-10-03",
            start_hour=16, end_hour=18, total_price=2000,
            status=Booking.Status.CANCELLED,
        )
        yield Client()
    finally:
        connection.close()
        connection.settings_dict["NAME"] = original_name


@pytest.fixture
def web_client(guest_client):
    guest_client.force_login(get_user_model().objects.get(username="ivan"))
    return guest_client
