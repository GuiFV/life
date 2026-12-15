from unittest import mock

import pytest
from django.contrib.auth.models import User
from django.core import mail
from django.urls import reverse

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize('name', ['account_login', 'account_signup', 'account_reset_password'])
def test_account_pages_render(client, name):
    assert client.get(reverse(name)).status_code == 200


def test_login_with_valid_credentials(client, user):
    response = client.post(reverse('account_login'), {'login': 'alice', 'password': 's3cret-pass!'})
    assert response.status_code == 302
    assert client.session['_auth_user_id'] == str(user.pk)


def test_login_with_wrong_password(client, user):
    response = client.post(reverse('account_login'), {'login': 'alice', 'password': 'nope'})
    assert response.status_code == 200
    assert '_auth_user_id' not in client.session


def test_logout(auth_client):
    response = auth_client.post(reverse('account_logout'))
    assert response.status_code == 302
    assert '_auth_user_id' not in auth_client.session


def _captcha(valid):
    return mock.patch('django_recaptcha.fields.client.submit',
                      return_value=mock.Mock(is_valid=valid, error_codes=[], extra_data={}))


def test_signup_with_valid_captcha(client):
    with _captcha(True):
        response = client.post(reverse('account_signup'), {
            'username': 'carol', 'email': 'carol@example.com',
            'password1': 'Very-l0ng-pass!', 'password2': 'Very-l0ng-pass!',
            'g-recaptcha-response': 'token',
        })
    assert response.status_code == 302
    assert User.objects.filter(username='carol').exists()


def test_signup_with_invalid_captcha(client):
    with _captcha(False):
        response = client.post(reverse('account_signup'), {
            'username': 'carol', 'email': 'carol@example.com',
            'password1': 'Very-l0ng-pass!', 'password2': 'Very-l0ng-pass!',
            'g-recaptcha-response': 'token',
        })
    assert response.status_code == 200
    assert not User.objects.filter(username='carol').exists()


def test_password_reset_sends_email(client, user):
    with _captcha(True):
        response = client.post(reverse('account_reset_password'),
                               {'email': user.email, 'g-recaptcha-response': 'token'})
    assert response.status_code == 302
    assert len(mail.outbox) == 1
    assert user.email in mail.outbox[0].to
