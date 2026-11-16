from django.contrib import admin

from bookings.models import Booking
from .models import Studio


class BookingInline(admin.TabularInline):
    model = Booking
    extra = 0
    fields = ("user", "booking_date", "start_hour", "end_hour", "status")
    readonly_fields = ("total_price",)


@admin.register(Studio)
class StudioAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "slug", "area", "price_per_hour")
    list_display_links = ("name",)
    search_fields = ("name", "slug")
    list_filter = ("area",)
    ordering = ("name",)
    list_per_page = 20
    prepopulated_fields = {"slug": ("name",)}
    inlines = (BookingInline,)
