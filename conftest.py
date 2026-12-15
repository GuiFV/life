import datetime

import pytest
from django.contrib.auth.models import User


@pytest.fixture(autouse=True)
def _test_settings(settings):
    """Keep tests independent of the local .env: plain static storage, no https redirect, local mail."""
    settings.SECURE_SSL_REDIRECT = False
    settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
    settings.ALLOWED_HOSTS = ['testserver']
    settings.PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username='alice', email='alice@example.com', password='s3cret-pass!',
        first_name='Alice', last_name='Smith',
    )


@pytest.fixture
def other_user(db):
    return User.objects.create_user(username='bob', email='bob@example.com', password='s3cret-pass!')


@pytest.fixture
def staff_user(db):
    return User.objects.create_superuser(username='admin', email='admin@example.com', password='s3cret-pass!')


@pytest.fixture
def auth_client(client, user):
    client.force_login(user)
    return client


@pytest.fixture
def staff_client(client, staff_user):
    client.force_login(staff_user)
    return client


@pytest.fixture
def goal_data():
    return {
        'name': 'Learn piano',
        'description': 'Practise daily',
        'type': 'pr',
        'effort': 'hi',
        'area': 'pe',
        'important': 3,
        'urgent': 4,
        'start_date': datetime.date(2026, 1, 1).isoformat(),
        'end_date': datetime.date(2026, 6, 1).isoformat(),
    }
