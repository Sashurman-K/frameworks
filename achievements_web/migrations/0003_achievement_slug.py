from django.db import migrations, models


def populate_slugs(apps, schema_editor):
    achievement = apps.get_model("achievements_web", "Achievement")
    objects = achievement.objects.using(schema_editor.connection.alias)
    # Историческая модель не вызывает современный save(); каждый старый ID уникален.
    for pk in objects.values_list("pk", flat=True).iterator():
        objects.filter(pk=pk).update(slug=f"achievement-{pk}")


class Migration(migrations.Migration):
    dependencies = [
        ("achievements_web",
         "0002_remove_confirmation_confirmation_valid_status_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="achievement",
            name="slug",
            field=models.SlugField(
                "Slug", max_length=180, unique=True, null=True, blank=True,
                editable=False,
                help_text="Формируется автоматически и сохраняется при переименовании.",
            ),
        ),
        migrations.RunPython(populate_slugs, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="achievement",
            name="slug",
            field=models.SlugField(
                "Slug", max_length=180, unique=True, blank=True, editable=False,
                help_text="Формируется автоматически и сохраняется при переименовании.",
            ),
        ),
        migrations.AddConstraint(
            model_name="achievement",
            constraint=models.CheckConstraint(
                condition=~models.Q(slug=""), name="achievement_slug_not_empty",
            ),
        ),
    ]
