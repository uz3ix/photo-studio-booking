"""Страницы бронирований и статистики."""
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Count, F, Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views.decorators.http import require_POST, require_safe
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from photostudio.mixins import DataMixin
from studios.models import Studio

from .forms import SORT_OPTIONS, BookingFilterForm, BookingForm
from .models import Booking


class BookingListView(LoginRequiredMixin, DataMixin, ListView):
    model = Booking
    context_object_name = "bookings"
    title_page = "Активные бронирования"
    allow_empty = True
    ordering = (SORT_OPTIONS["date"][0], "id")
    extra_context = {
        "page_description": "Фильтры по дате и фотостудии",
    }

    def get_queryset(self):
        self.filter_form = BookingFilterForm(self.request.GET or None)
        queryset = Booking.objects.active().accessible_to(
            self.request.user, "bookings.view_booking",
        ).select_related("studio", "user")
        if not self.filter_form.is_bound:
            return queryset.order_by(*self.ordering)
        if not self.filter_form.is_valid():
            return queryset.none()

        data = self.filter_form.cleaned_data
        if data["date"]:
            queryset = queryset.for_date(data["date"])
        if data["studio"]:
            queryset = queryset.filter(studio=data["studio"])
        return queryset.order_by(
            SORT_OPTIONS[data["sort"] or "date"][0], "id",
        )

    def paginate_queryset(self, queryset, page_size):
        paginator = self.get_paginator(queryset, page_size)
        page = paginator.get_page(self.request.GET.get(self.page_kwarg))
        return paginator, page, page.object_list, page.has_other_pages()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["filter_form"] = self.filter_form
        return context


class BookingDetailView(LoginRequiredMixin, DataMixin, DetailView):
    model = Booking
    context_object_name = "booking"
    pk_url_kwarg = "booking_id"

    def get_queryset(self):
        return super().get_queryset().accessible_to(
            self.request.user, "bookings.view_booking",
        ).select_related("studio", "user")

    def get_context_data(self, **kwargs):
        return self.get_mixin_context(
            super().get_context_data(**kwargs),
            title=f"Бронирование №{self.object.pk}",
        )


class BookingFormMixin(DataMixin):
    model = Booking
    form_class = BookingForm
    template_name = "bookings/booking_form.html"

    def get_success_url(self):
        return reverse("bookings:detail", args=[self.object.pk])

    @method_decorator(transaction.atomic)
    def post(self, request, *args, **kwargs):
        # На SQLite IMMEDIATE сериализует проверку интервала и запись.
        return super().post(request, *args, **kwargs)


class BookingCreateView(LoginRequiredMixin, BookingFormMixin, CreateView):
    title_page = "Новое бронирование"

    def form_valid(self, form):
        form.instance.user = self.request.user
        return super().form_valid(form)


class BookingUpdateView(LoginRequiredMixin, BookingFormMixin, UpdateView):
    title_page = "Редактирование бронирования"
    pk_url_kwarg = "booking_id"

    def get_queryset(self):
        return super().get_queryset().accessible_to(
            self.request.user, "bookings.change_booking",
        )

    def get_success_url(self):
        if self.object.user_id == self.request.user.pk or (
            self.request.user.has_perm("bookings.view_booking")
        ):
            return super().get_success_url()
        return reverse("bookings:list")


@login_required
@require_POST
def booking_cancel(request: HttpRequest, booking_id: int) -> HttpResponse:
    with transaction.atomic():
        queryset = Booking.objects.active().accessible_to(
            request.user, "bookings.cancel_booking",
        )
        booking = get_object_or_404(queryset, pk=booking_id)
        queryset.filter(pk=booking.pk).update(status=Booking.Status.CANCELLED)
    if booking.user_id == request.user.pk or (
        request.user.has_perm("bookings.view_booking")
    ):
        return redirect("bookings:detail", booking_id=booking.pk)
    return redirect("bookings:list")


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
