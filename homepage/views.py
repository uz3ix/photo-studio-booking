"""Главная страница и общая обработка ошибок через шаблоны."""
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.views.generic import TemplateView


def error_response(
    request: HttpRequest, title: str, status: int,
) -> HttpResponse:
    """Вернуть страницу ошибки с общей навигацией."""
    return render(request, "error.html", {"title": title}, status=status)


class HomePageView(TemplateView):
    """Показать назначение сервиса и ссылки на разделы."""

    template_name = "homepage/index.html"
