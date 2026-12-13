from django.contrib import admin

from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "id", "studio", "user", "booking_date", "start_hour", "end_hour",
        "status", "total_price",
    )
    list_display_links = ("id",)
    search_fields = ("studio__name", "user__username", "user__name")
    list_filter = ("status", "booking_date", "studio")
    ordering = ("-booking_date", "start_hour")
    list_per_page = 20
    list_select_related = ("studio", "user")
