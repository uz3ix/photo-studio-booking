from django.db import migrations, models


def migrate_status(apps, schema_editor):
    Booking = apps.get_model("bookings", "Booking")
    for booking in Booking.objects.all():
        status = "CANCELLED" if booking.is_cancelled else "ACTIVE"
        Booking.objects.filter(pk=booking.pk).update(status=status)


class Migration(migrations.Migration):
    dependencies = [
        ("bookings", "0001_initial"),
    ]
    operations = [
        migrations.AddField(
            model_name="booking",
            name="status",
            field=models.CharField(
                choices=[
                    ("ACTIVE", "Активно"),
                    ("CANCELLED", "Отменено"),
                    ("COMPLETED", "Завершено"),
                ],
                default="ACTIVE",
                max_length=12,
            ),
        ),
        migrations.RunPython(migrate_status, migrations.RunPython.noop),
        migrations.RemoveField(model_name="booking", name="is_cancelled"),
    ]
