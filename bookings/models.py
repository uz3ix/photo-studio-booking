"""Django-модели пользователя и бронирования."""
from django.db import models

from studios.models import Studio


class User(models.Model):
    """Учётная запись проекта, совместимая с прежним JSON-хранилищем."""
    login = models.CharField(max_length=80, unique=True)
    password = models.CharField(max_length=128, blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["login"]
        verbose_name = "пользователь"
        verbose_name_plural = "пользователи"

    def __str__(self) -> str:
        return self.login


class Booking(models.Model):
    """Бронирование фотостудии пользователем на выбранный интервал."""
    studio = models.ForeignKey(
        Studio, on_delete=models.PROTECT, related_name="bookings",
    )
    user = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="bookings",
    )
    booking_date = models.DateField()
    start_hour = models.PositiveSmallIntegerField()
    end_hour = models.PositiveSmallIntegerField()
    is_cancelled = models.BooleanField(default=False)
    total_price = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["booking_date", "start_hour", "id"]
        verbose_name = "бронирование"
        verbose_name_plural = "бронирования"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(start_hour__gte=9, end_hour__lte=18)
                & models.Q(end_hour__gt=models.F("start_hour")),
                name="booking_hours_within_studio_schedule",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.studio} — {self.booking_date}"
