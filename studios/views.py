"""Страницы фотостудий, построенные на Django ORM."""
from datetime import date

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.http import require_safe
from django.views.generic import DetailView

from bookings.models import Booking
from photostudio.mixins import DataMixin
from studios.models import Studio


@require_safe
def studios(request: HttpRequest) -> HttpResponse:
    """Показать каталог студий из базы ORM."""
    return render(request, "studios/studio_list.html", {
        "studios": Studio.objects.all(),
    })


class StudioDetailView(DataMixin, DetailView):
    """Показать студию и свободные часы на сегодня."""

    model = Studio
    context_object_name = "studio"
    pk_url_kwarg = "studio_id"

    def get_context_data(self, **kwargs):
        today = timezone.localdate()
        busy = list(Booking.objects.active().filter(
            studio=self.object, booking_date=today,
        ).values_list("start_hour", "end_hour"))
        slots = [
            {
                "start": hour,
                "end": hour + 1,
                "is_free": not any(start <= hour < end for start, end in busy),
            }
            for hour in range(9, 18)
        ]
        return self.get_mixin_context(
            super().get_context_data(**kwargs),
            title=self.object.name, today=today, slots=slots,
        )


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
