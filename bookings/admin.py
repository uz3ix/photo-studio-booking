from django.contrib import admin

from .models import Booking, User


class BookingInline(admin.TabularInline):
    model = Booking
    extra = 0
    fields = (
        "studio", "booking_date", "start_hour", "end_hour", "status",
        "total_price",
    )


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("id", "login", "is_active", "booking_count")
    list_display_links = ("login",)
    search_fields = ("login",)
    list_filter = ("is_active",)
    ordering = ("login",)
    list_per_page = 20
    inlines = (BookingInline,)

    @admin.display(description="Бронирований")
    def booking_count(self, obj):
        return obj.bookings.count()


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "id", "studio", "user", "booking_date", "start_hour", "end_hour",
        "status", "total_price",
    )
    list_display_links = ("id",)
    search_fields = ("studio__name", "user__login")
    list_filter = ("status", "booking_date", "studio")
    ordering = ("-booking_date", "start_hour")
    list_per_page = 20
    list_select_related = ("studio", "user")
