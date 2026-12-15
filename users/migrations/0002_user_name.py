from django.db import migrations, models


def preserve_user_metadata(apps, schema_editor):
    User = apps.get_model("users", "User")
    for user in User.objects.all().iterator():
        user.name = " ".join(filter(None, [user.first_name, user.last_name]))
        user.name = user.name or user.username
        user.save(update_fields=["name"])
    ContentType = apps.get_model("contenttypes", "ContentType")
    old = ContentType.objects.filter(app_label="auth", model="user").first()
    if old and not ContentType.objects.filter(app_label="users", model="user").exists():
        old.app_label = "users"
        old.save(update_fields=["app_label"])


class Migration(migrations.Migration):
    dependencies = [("users", "0001_initial")]
    operations = [
        migrations.AddField(
            model_name="user", name="name",
            field=models.CharField("Имя для отображения", max_length=150, default=""),
            preserve_default=False,
        ),
        migrations.RunPython(preserve_user_metadata, migrations.RunPython.noop),
    ]
