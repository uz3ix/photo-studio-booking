from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from bookings.models import Booking
from studios.models import Studio


SORT_OPTIONS = {
    "date": ("booking_date", "Сначала ранние"),
    "date_desc": ("-booking_date", "Сначала поздние"),
    "studio": ("studio__name", "По названию студии"),
    "price": ("total_price", "Сначала дешевле"),
    "price_desc": ("-total_price", "Сначала дороже"),
}


class BookingFilterForm(forms.Form):
    date = forms.DateField(
        required=False,
        label="Дата",
        widget=forms.DateInput(
            attrs={"type": "date", "class": "form-control"},
        ),
    )
    studio = forms.ModelChoiceField(
        required=False,
        queryset=Studio.objects.all(),
        label="Фотостудия",
        empty_label="Все фотостудии",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    sort = forms.ChoiceField(
        required=False,
        initial="date",
        choices=[(key, label) for key, (_, label) in SORT_OPTIONS.items()],
        label="Сортировка",
        widget=forms.Select(attrs={"class": "form-select"}),
    )


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = (
            "studio", "booking_date", "start_hour", "end_hour",
        )
        labels = {
            "studio": "Фотостудия",
            "booking_date": "Дата бронирования",
            "start_hour": "Начало",
            "end_hour": "Окончание",
        }
        widgets = {
            "booking_date": forms.DateInput(
                format="%Y-%m-%d",
                attrs={"type": "date", "class": "form-control"},
            ),
            "studio": forms.Select(attrs={"class": "form-select"}),
            "start_hour": forms.NumberInput(
                attrs={"class": "form-control", "min": 9, "max": 17},
            ),
            "end_hour": forms.NumberInput(
                attrs={"class": "form-control", "min": 10, "max": 18},
            ),
        }

    def clean_booking_date(self):
        booking_date = self.cleaned_data["booking_date"]
        if booking_date < timezone.localdate():
            raise ValidationError("Дата бронирования не может быть в прошлом.")
        return booking_date

    def clean(self):
        cleaned = super().clean()
        studio = cleaned.get("studio")
        booking_date = cleaned.get("booking_date")
        start = cleaned.get("start_hour")
        end = cleaned.get("end_hour")
        values = (studio, booking_date, start, end)
        if not all(value is not None for value in values):
            return cleaned
        if not 9 <= start < end <= 18:
            raise ValidationError("Укажите интервал с 9:00 до 18:00.")
        conflicts = Booking.objects.active().filter(
            studio=studio,
            booking_date=booking_date,
            start_hour__lt=end,
            end_hour__gt=start,
        )
        if self.instance.pk:
            conflicts = conflicts.exclude(pk=self.instance.pk)
        if conflicts.exists():
            raise ValidationError("Выбранное время уже занято.")
        return cleaned

    def save(self, commit=True):
        booking = super().save(commit=False)
        booking.total_price = (
            booking.end_hour - booking.start_hour
        ) * booking.studio.price_per_hour
        if commit:
            booking.save()
        return booking
