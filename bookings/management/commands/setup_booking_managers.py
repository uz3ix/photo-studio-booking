from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction


class Command(BaseCommand):
    help = "Создаёт группу менеджеров и при необходимости добавляет аккаунт."

    def add_arguments(self, parser):
        parser.add_argument("--username", help="Логин существующего аккаунта.")

    @transaction.atomic
    def handle(self, *args, **options):
        username = options["username"]
        user = None
        if username:
            user = get_user_model().objects.filter(username=username).first()
            if user is None:
                raise CommandError(f"Аккаунт {username} не найден.")

        group, _ = Group.objects.get_or_create(name="Менеджеры бронирований")
        codes = ("view_booking", "change_booking", "cancel_booking")
        permissions = list(Permission.objects.filter(
            content_type__app_label="bookings",
            content_type__model="booking", codename__in=codes,
        ))
        if len(permissions) != len(codes):
            raise CommandError("Сначала выполните python manage.py migrate.")
        group.permissions.add(*permissions)
        if user is not None:
            user.groups.add(group)
        self.stdout.write(self.style.SUCCESS("Группа менеджеров настроена."))
