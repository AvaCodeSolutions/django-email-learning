from django.db import migrations, models


def rename_to_active(apps, schema_editor):  # type: ignore[no-untyped-def]
    Organization = apps.get_model("django_email_learning", "Organization")
    Organization.objects.filter(status="published").update(status="active")
    Organization.objects.filter(status="draft").update(status="inactive")


def rename_to_published(apps, schema_editor):  # type: ignore[no-untyped-def]
    Organization = apps.get_model("django_email_learning", "Organization")
    Organization.objects.filter(status="active").update(status="published")
    Organization.objects.filter(status="inactive").update(status="draft")


class Migration(migrations.Migration):
    dependencies = [
        ("django_email_learning", "0044_organization_status"),
    ]

    operations = [
        migrations.AlterField(
            model_name="organization",
            name="status",
            field=models.CharField(
                choices=[("active", "Active"), ("inactive", "Inactive")], default="active", max_length=20
            ),
        ),
        migrations.RunPython(rename_to_active, rename_to_published),
    ]
