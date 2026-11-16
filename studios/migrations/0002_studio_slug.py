from django.db import migrations, models
from django.utils.text import slugify


def fill_slugs(apps, schema_editor):
    Studio = apps.get_model("studios", "Studio")
    for studio in Studio.objects.order_by("pk"):
        base = slugify(studio.name) or f"studio-{studio.pk}"
        slug = base
        suffix = 2
        while Studio.objects.filter(slug=slug).exclude(pk=studio.pk).exists():
            slug = f"{base}-{suffix}"
            suffix += 1
        Studio.objects.filter(pk=studio.pk).update(slug=slug)


class Migration(migrations.Migration):
    dependencies = [("studios", "0001_initial")]
    operations = [
        migrations.AddField(
            model_name="studio",
            name="slug",
            field=models.SlugField(
                blank=True, default="", max_length=140,
            ),
        ),
        migrations.RunPython(fill_slugs, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="studio",
            name="slug",
            field=models.SlugField(
                blank=True, default="", max_length=140, unique=True,
            ),
        ),
    ]
