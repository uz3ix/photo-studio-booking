"""Страницы бронирований и статистики на Django ORM."""
from django.core.paginator import Paginator
from django.db.models import Count, F, Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_http_methods, require_safe

from bookings.models import Booking
from bookings.forms import BookingFilterForm, BookingForm
from studios.models import Studio

SORT_FIELDS = {
    "date": "booking_date",
    "date_desc": "-booking_date",
    "studio": "studio__name",
    "price": "total_price",
    "price_desc": "-total_price",
}


def _booking_filters(request: HttpRequest):
    """Проверить GET-фильтры и вернуть условия ORM."""
    filters = {"status": Booking.Status.ACTIVE}
    error = None
    raw_date = request.GET.get("date", "").strip()
    if raw_date:
        from datetime import date
        try:
            filters["booking_date"] = date.fromisoformat(raw_date)
        except ValueError:
            error = "Укажите корректную дату."
    studio_id = request.GET.get("studio", "").strip()
    if studio_id:
        if studio_id.isdigit():
            filters["studio_id"] = int(studio_id)
        else:
            error = "Выберите фотостудию из списка."
    user_id = request.GET.get("user", "").strip()
    if user_id:
        if user_id.isdigit():
            filters["user_id"] = int(user_id)
        else:
            error = "Выберите пользователя из списка."
    return filters, error, raw_date, studio_id


@require_safe
def bookings(request: HttpRequest) -> HttpResponse:
    """Показать активные брони с фильтрами, сортировкой и пагинацией."""
    filters, error, raw_date, studio_id = _booking_filters(request)
    filter_form = BookingFilterForm(request.GET or None)
    if filter_form.is_bound and not filter_form.is_valid():
        error = "Проверьте параметры фильтрации."
    sort = request.GET.get("sort", "date")
    order_by = SORT_FIELDS.get(sort, SORT_FIELDS["date"])
    queryset = Booking.objects.none()
    if error is None:
        queryset = (Booking.objects.filter(**filters)
                    .annotate(studio_name=F("studio__name"),
                              user_login=F("user__login"))
                    .values(
                        "id", "booking_date", "start_hour", "end_hour",
                        "total_price", "studio_name", "user_login",
                    )
                    .order_by(order_by, "id"))
    paginator = Paginator(queryset, 5)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(request, "bookings/booking_list.html", {
        "bookings": page_obj.object_list,
        "page_obj": page_obj,
        "date_filter": raw_date,
        "studio_filter": studio_id,
        "sort": sort if sort in SORT_FIELDS else "date",
        "studios": Studio.objects.all(),
        "error": error,
        "filter_form": filter_form,
    })


@require_http_methods(["GET", "POST"])
def booking_create(request: HttpRequest) -> HttpResponse:
    form = BookingForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        booking = form.save()
        return redirect("bookings:detail", booking_id=booking.pk)
    return render(request, "bookings/booking_form.html", {
        "form": form, "title": "Новое бронирование",
    })


@require_http_methods(["GET", "POST"])
def booking_edit(request: HttpRequest, booking_id: int) -> HttpResponse:
    booking = get_object_or_404(Booking, pk=booking_id)
    form = BookingForm(request.POST or None, instance=booking)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("bookings:detail", booking_id=booking.pk)
    return render(request, "bookings/booking_form.html", {
        "form": form, "title": "Редактирование бронирования",
    })


@require_http_methods(["POST"])
def booking_cancel(request: HttpRequest, booking_id: int) -> HttpResponse:
    booking = get_object_or_404(Booking, pk=booking_id)
    booking.status = Booking.Status.CANCELLED
    booking.save(update_fields=["status"])
    return redirect("bookings:detail", booking_id=booking.pk)


@require_safe
def booking_detail(request: HttpRequest, booking_id: int) -> HttpResponse:
    """Показать одну бронь вместе со студией и пользователем."""
    booking = get_object_or_404(
        Booking.objects.select_related("studio", "user"), pk=booking_id,
    )
    return render(
        request,
        "bookings/booking_detail.html",
        {"booking": booking},
    )


@require_safe
def statistics(request: HttpRequest) -> HttpResponse:
    """Подсчитать активные брони по студиям, включая студии без броней."""
    items = (Studio.objects.annotate(
        studio_name=F("name"),
        bookings_count=Count(
            "bookings", filter=Q(bookings__status=Booking.Status.ACTIVE),
        ),
    ).values("studio_name", "bookings_count")
      .order_by("-bookings_count", "name"))
    return render(
        request,
        "bookings/statistics.html",
        {"statistics": items},
    )
