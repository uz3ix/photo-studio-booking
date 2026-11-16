"""Импорт данных ПР7 в Django ORM с сохранением идентификаторов."""
from datetime import date
from pathlib import Path
import sqlite3

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from bookings.models import Booking, User
from studios.models import Studio


class Command(BaseCommand):
    help = "Переносит studios, users и bookings из базы ПР7 в ORM-базу."

    def add_arguments(self, parser):
        parser.add_argument("--source", type=Path, default=(
            settings.DATA_DIR / "photo_studio.sqlite"
        ))

    @transaction.atomic
    def handle(self, *args, **options):
        source = options["source"]
        if not source.exists():
            raise CommandError(f"Файл базы ПР7 не найден: {source}")
        connection = sqlite3.connect(source)
        connection.row_factory = sqlite3.Row
        try:
            studios = connection.execute("SELECT * FROM studios").fetchall()
            users = connection.execute("SELECT * FROM users").fetchall()
            bookings = connection.execute(
                "SELECT * FROM bookings"
            ).fetchall()
        except sqlite3.Error as error:
            message = f"Не удалось прочитать базу ПР7: {error}"
            raise CommandError(message) from error
        finally:
            connection.close()

        for row in studios:
            Studio.objects.update_or_create(
                pk=row["id"], defaults={
                    "name": row["name"], "area": row["area"],
                    "price_per_hour": row["price_per_hour"],
                },
            )
        for row in users:
            User.objects.update_or_create(
                pk=row["id"], defaults={
                    "login": row["login"], "password": row["password"],
                    "is_active": bool(row["is_active"]),
                },
            )
        for row in bookings:
            Booking.objects.update_or_create(
                pk=row["id"], defaults={
                    "studio_id": row["studio_id"],
                    "user_id": row["user_id"],
                    "booking_date": date.fromisoformat(row["booking_date"]),
                    "start_hour": row["start_hour"],
                    "end_hour": row["end_hour"],
                    "status": (
                        Booking.Status.CANCELLED
                        if row["is_cancelled"]
                        else Booking.Status.ACTIVE
                    ),
                    "total_price": row["total_price"],
                },
            )
        self.stdout.write(self.style.SUCCESS(
            f"Импортировано: студий {len(studios)}, "
            f"пользователей {len(users)}, "
            f"бронирований {len(bookings)}."
        ))
