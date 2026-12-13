"""Проверки HTTP-страниц бронирований и SQL-статистики."""

import pytest
from django.conf import settings
from django.utils.html import strip_tags

from bookings.models import Booking


def test_booking_list(web_client):
    response = web_client.get("/bookings/")
    assert response.status_code == 200
    html = response.content.decode()
    assert "Активные бронирования" in html and "отменённых" not in html
    assert 'href="/bookings/1/"' in html


def test_booking_detail(web_client):
    response = web_client.get("/bookings/1/")
    assert response.status_code == 200
    html = response.content.decode()
    assert "ivan" in html and "2000" in html
    assert 'href="/studios/1/"' in html
    assert "hidden-password" not in html
    assert "<script>alert" not in html


@pytest.mark.parametrize("url", ["/bookings/99/", "/bookings/no/"])
def test_booking_not_found(web_client, url):
    assert web_client.get(url).status_code == 404


def test_empty_bookings(web_client):
    Booking.objects.all().delete()
    assert "Активных бронирований не найдено" in (
        web_client.get("/bookings/").content.decode()
    )


def test_database_error(web_client, monkeypatch):
    def raise_database_error(*args, **kwargs):
        raise RuntimeError("database unavailable")

    monkeypatch.setattr(Booking.objects, "active", raise_database_error)
    with pytest.raises(RuntimeError):
        web_client.get("/bookings/")


def test_booking_read_only(web_client):
    path = settings.DATA_DIR / "date_of_booking.json"
    before = path.read_bytes()
    assert web_client.post("/bookings/1/").status_code == 405
    web_client.get("/bookings/")
    assert path.read_bytes() == before


def test_booking_status_include_and_length_filter(web_client):
    html = web_client.get("/bookings/").content.decode()
    assert "Найдено: 1" in html
    assert "ivan" in html


def test_statistics_uses_grouped_orm_result(web_client):
    response = web_client.get("/bookings/statistics/")
    assert response.status_code == 200
    html = response.content.decode()
    plain_text = " ".join(strip_tags(html).split())
    assert "Количество активных бронирований: 1" in plain_text
