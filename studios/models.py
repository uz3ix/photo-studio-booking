"""Django-модель фотостудии."""
from django.db import models


class Studio(models.Model):
    """Фотостудия с залом, площадью и почасовым тарифом."""
    name = models.CharField(max_length=120)
    area = models.PositiveIntegerField()
    price_per_hour = models.PositiveIntegerField()

    class Meta:
        ordering = ["name"]
        verbose_name = "фотостудия"
        verbose_name_plural = "фотостудии"

    def __str__(self) -> str:
        return self.name
