"""Страницы фотостудий, построенные на Django ORM."""
from datetime import date

from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_safe

from bookings.models import Booking
from studios.models import Studio


@require_safe
def studios(request: HttpRequest) -> HttpResponse:
    """Показать каталог студий из базы ORM."""
    return render(request, "studios/studio_list.html", {
        "studios": Studio.objects.all(),
    })


@require_safe
def studio_detail(request: HttpRequest, studio_id: int) -> HttpResponse:
    """Показать студию и свободные часы на сегодня."""
    studio = get_object_or_404(Studio, pk=studio_id)
    today = timezone.localdate()
    busy = Booking.objects.filter(
        studio=studio, booking_date=today,
        status=Booking.Status.ACTIVE,
    ).values_list("start_hour", "end_hour")
    slots = [
        {
            "start": hour,
            "end": hour + 1,
            "is_free": not any(start <= hour < end for start, end in busy),
        }
        for hour in range(9, 18)
    ]
    return render(request, "studios/studio_detail.html", {
        "studio": studio, "today": today, "slots": slots,
    })


@require_safe
def studio_slug_detail(request: HttpRequest, slug: str) -> HttpResponse:
    studio = get_object_or_404(Studio, slug=slug)
    return studio_detail(request, studio.pk)


@require_safe
def available_studios(request: HttpRequest) -> HttpResponse:
    """Найти студии без активных бронирований на корректную дату."""
    raw_date = request.GET.get("date", "").strip()
    booking_date = None
    error = None
    items = Studio.objects.none()
    if raw_date:
        try:
            booking_date = date.fromisoformat(raw_date)
        except ValueError:
            error = "Укажите корректную дату."
        else:
            busy_ids = Booking.objects.filter(
                booking_date=booking_date, status=Booking.Status.ACTIVE,
            ).values_list("studio_id", flat=True)
            items = Studio.objects.exclude(pk__in=busy_ids).order_by("name")
    return render(request, "studios/available.html", {
        "studios": items, "booking_date": raw_date, "error": error,
    })
