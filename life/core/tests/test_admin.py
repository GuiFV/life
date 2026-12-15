import pytest
from django.contrib import admin
from django.urls import reverse

pytestmark = pytest.mark.django_db

MODELS = [(m._meta.app_label, m._meta.model_name) for m in admin.site._registry]


def test_admin_index(staff_client):
    assert staff_client.get(reverse('admin:index')).status_code == 200


def test_admin_requires_staff(auth_client):
    assert auth_client.get(reverse('admin:index')).status_code == 302


@pytest.mark.parametrize('app,model', MODELS)
def test_changelist_and_add_pages(staff_client, app, model):
    assert staff_client.get(reverse(f'admin:{app}_{model}_changelist')).status_code == 200
    assert staff_client.get(reverse(f'admin:{app}_{model}_add')).status_code == 200
