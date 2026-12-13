"""Импорт данных ПР7 в Django ORM с сохранением идентификаторов."""
from datetime import date
from pathlib import Path
import sqlite3

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from bookings.models import Booking
from studios.models import Studio


class Command(BaseCommand):
    help = "Переносит studios, users и bookings из базы ПР7 в ORM-базу."

    def add_arguments(self, parser):
        parser.add_argument("--source", type=Path, default=(
            settings.DATA_DIR / "photo_studio.sqlite"
        ))
        parser.add_argument(
            "--orm-source", type=Path,
            help="Старая база Django (data/django.sqlite3) вместо базы ПР7.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        User = get_user_model()
        source = options["orm_source"] or options["source"]
        if not source.is_file():
            raise CommandError(f"Файл исходной базы не найден: {source}")
        if any(model.objects.exists() for model in (Studio, User, Booking)):
            raise CommandError(
                "Импорт выполняется в пустую базу до создания аккаунтов."
            )
        connection = sqlite3.connect(source.resolve().as_uri() + "?mode=ro",
                                     uri=True)
        connection.row_factory = sqlite3.Row
        try:
            if options["orm_source"]:
                studios = connection.execute("SELECT * FROM studios_studio")
                users = connection.execute("SELECT * FROM bookings_user")
                bookings = connection.execute("SELECT * FROM bookings_booking")
            else:
                studios = connection.execute("SELECT * FROM studios")
                users = connection.execute("SELECT * FROM users")
                bookings = connection.execute("SELECT * FROM bookings")
            studios, users, bookings = (
                cursor.fetchall() for cursor in (studios, users, bookings)
            )
        except sqlite3.Error as error:
            message = f"Не удалось прочитать исходную базу: {error}"
            raise CommandError(message) from error
        finally:
            connection.close()

        for row in studios:
            Studio.objects.create(
                pk=row["id"], name=row["name"], area=row["area"],
                price_per_hour=row["price_per_hour"],
                slug=row["slug"] if "slug" in row.keys() else "",
            )
        for row in users:
            user = User(
                pk=row["id"], username=row["login"],
                is_active=bool(row["is_active"]),
            )
            user.set_unusable_password()
            user.save(force_insert=True)
        for row in bookings:
            status = row["status"] if "status" in row.keys() else (
                Booking.Status.CANCELLED if row["is_cancelled"]
                else Booking.Status.ACTIVE
            )
            Booking.objects.create(
                pk=row["id"], studio_id=row["studio_id"],
                user_id=row["user_id"],
                booking_date=date.fromisoformat(row["booking_date"]),
                start_hour=row["start_hour"], end_hour=row["end_hour"],
                status=status, total_price=row["total_price"],
            )
        self.stdout.write(self.style.SUCCESS(
            f"Импортировано: студий {len(studios)}, "
            f"пользователей {len(users)}, "
            f"бронирований {len(bookings)}."
        ))
