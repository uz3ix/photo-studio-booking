from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from bookings.models import Booking

from .models import User


class BookingInline(admin.TabularInline):
    model = Booking
    extra = 0
    show_change_link = True
    readonly_fields = (
        "studio", "booking_date", "start_hour", "end_hour",
        "status", "total_price",
    )

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("username", "name", "email", "is_staff", "is_active")
    search_fields = ("username", "name", "email")
    fieldsets = UserAdmin.fieldsets + (
        ("Профиль", {"fields": ("name",)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Профиль", {"fields": ("name", "email")}),
    )
    inlines = (BookingInline,)
