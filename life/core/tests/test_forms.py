from unittest import mock

import pytest

from life.core.forms import (
    CustomResetPasswordForm, CustomSignupForm, GoalForm, GoogleAgendaForm, NotesForm, UserUpdateForm,
)


@pytest.mark.django_db
class TestGoalForm:
    def test_valid(self, goal_data):
        assert GoalForm(data=goal_data).is_valid()

    def test_start_after_end_is_invalid(self, goal_data):
        goal_data.update(start_date='2026-06-01', end_date='2026-01-01')
        form = GoalForm(data=goal_data)
        assert not form.is_valid()
        assert 'Start date must be earlier than end date' in form.non_field_errors()

    def test_same_start_and_end_is_invalid(self, goal_data):
        goal_data.update(end_date=goal_data['start_date'])
        assert not GoalForm(data=goal_data).is_valid()

    def test_end_date_optional(self, goal_data):
        goal_data['end_date'] = ''
        assert GoalForm(data=goal_data).is_valid()

    def test_user_and_matrix_are_excluded(self):
        assert 'user' not in GoalForm().fields
        assert 'matrix' not in GoalForm().fields


def test_notes_form_is_optional():
    assert NotesForm(data={'my_notes': ''}).is_valid()


def test_google_agenda_form_requires_agenda():
    assert not GoogleAgendaForm(data={'agenda_id': ''}).is_valid()
    assert GoogleAgendaForm(data={'agenda_id': 'x'}).is_valid()


@pytest.mark.django_db
def test_user_update_form_hides_password(user):
    form = UserUpdateForm(instance=user, data={'username': 'alice2', 'first_name': 'A', 'last_name': 'S'})
    assert form.fields['password'].widget.input_type == 'hidden'
    assert form.is_valid(), form.errors
    form.save()
    user.refresh_from_db()
    assert user.username == 'alice2'


def _captcha(valid):
    return mock.patch('django_recaptcha.fields.client.submit',
                      return_value=mock.Mock(is_valid=valid, error_codes=[], extra_data={}))


@pytest.mark.django_db
class TestCaptchaForms:
    def test_signup_form_has_captcha(self):
        assert 'captcha' in CustomSignupForm().fields

    def test_reset_password_rejects_bad_captcha(self, user):
        with _captcha(False):
            form = CustomResetPasswordForm(data={'email': user.email, 'g-recaptcha-response': 'x'})
            assert not form.is_valid()
            assert 'captcha' in form.errors

    def test_reset_password_accepts_good_captcha(self, user):
        with _captcha(True):
            form = CustomResetPasswordForm(data={'email': user.email, 'g-recaptcha-response': 'x'})
            assert form.is_valid(), form.errors
