"""Django-модель фотостудии."""
from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Studio(models.Model):
    """Фотостудия с залом, площадью и почасовым тарифом."""
    name = models.CharField(max_length=120)
    slug = models.SlugField(
        max_length=140, unique=True, blank=True, default="",
    )
    area = models.PositiveIntegerField()
    price_per_hour = models.PositiveIntegerField()

    class Meta:
        ordering = ["name"]
        verbose_name = "фотостудия"
        verbose_name_plural = "фотостудии"

    def __str__(self) -> str:
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self) -> str:
        return reverse("studios:slug-detail", kwargs={"slug": self.slug})
