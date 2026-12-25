import importlib

from django.apps import apps

from django_email_learning.models import Organization

migration = importlib.import_module("django_email_learning.migrations.0045_organization_active_status")


def test_status_values_are_renamed_and_restored(db):
    organization = Organization.objects.create(name="Paused")

    def statuses():
        return dict(Organization.objects.values_list("id", "status"))

    Organization.objects.filter(id=1).update(status="published")
    Organization.objects.filter(id=organization.id).update(status="draft")

    migration.rename_to_active(apps, None)
    assert statuses() == {1: "active", organization.id: "inactive"}

    migration.rename_to_published(apps, None)
    assert statuses() == {1: "published", organization.id: "draft"}
