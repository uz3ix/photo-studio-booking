from studios.models import Studio


def project_context(request):
    return {
        "site_name": "Система бронирования фотостудий",
        "studio_count": Studio.objects.count(),
    }
