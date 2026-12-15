import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from life.core.models import Goal, GoogleAgenda, Notes

pytestmark = pytest.mark.django_db

PROTECTED = ['home', 'notes', 'profile', 'delete_account', 'gym']


@pytest.mark.parametrize('name', PROTECTED)
def test_anonymous_is_redirected_to_login(client, name):
    response = client.get(reverse(name))
    assert response.status_code == 302
    assert response.url.startswith(reverse('account_login'))


class TestHome:
    def test_renders_empty(self, auth_client):
        response = auth_client.get(reverse('home'))
        assert response.status_code == 200
        assert response.context['has_project_goals'] is False

    def test_create_goal(self, auth_client, user, goal_data):
        response = auth_client.post(reverse('home'), goal_data)
        assert response.status_code == 200
        goal = Goal.objects.get(user=user)
        assert goal.matrix == 12
        # the has_*_goals flags are computed before the save, so they only reflect it on the next request
        assert auth_client.get(reverse('home')).context['has_project_goals'] is True

    def test_invalid_goal_not_saved(self, auth_client, goal_data):
        goal_data['name'] = ''
        response = auth_client.post(reverse('home'), goal_data)
        assert response.status_code == 200
        assert response.context['form'].errors
        assert not Goal.objects.exists()

    def test_only_own_goals_listed(self, auth_client, user, other_user, goal_data):
        Goal.objects.create(user=other_user, name='Not mine', type='tr', effort='lo', start_date='2026-01-01', important=1, urgent=1)
        response = auth_client.get(reverse('home'))
        assert list(response.context['goals']) == []


class TestGoalEditDelete:
    @pytest.fixture
    def goal(self, user):
        return Goal.objects.create(user=user, name='Old', type='do', effort='lo', start_date='2026-01-01', important=1, urgent=1)

    def test_edit_get(self, auth_client, goal):
        response = auth_client.get(reverse('edit_goal', args=[goal.pk]))
        assert response.status_code == 200
        assert response.context['goal'] == goal

    def test_edit_post(self, auth_client, goal, goal_data):
        response = auth_client.post(reverse('edit_goal', args=[goal.pk]), goal_data)
        assert response.status_code == 302 and response.url == '/'
        goal.refresh_from_db()
        assert goal.name == 'Learn piano' and goal.matrix == 12

    def test_cannot_edit_someone_elses_goal(self, client, other_user, goal, goal_data):
        client.force_login(other_user)
        with pytest.raises(Goal.DoesNotExist):
            client.post(reverse('edit_goal', args=[goal.pk]), goal_data)
        goal.refresh_from_db()
        assert goal.name == 'Old'

    def test_delete(self, auth_client, goal):
        response = auth_client.get(reverse('delete_goal', args=[goal.pk]))
        assert response.status_code == 302
        assert not Goal.objects.filter(pk=goal.pk).exists()

    def test_cannot_delete_someone_elses_goal(self, client, other_user, goal):
        client.force_login(other_user)
        with pytest.raises(Goal.DoesNotExist):
            client.get(reverse('delete_goal', args=[goal.pk]))
        assert Goal.objects.filter(pk=goal.pk).exists()


class TestNotes:
    def test_get_creates_notes(self, auth_client, user):
        assert auth_client.get(reverse('notes')).status_code == 200
        assert Notes.objects.filter(user=user).exists()

    def test_post_saves(self, auth_client, user):
        response = auth_client.post(reverse('notes'), {'my_notes': '<p>hello</p>'})
        assert response.status_code == 302
        assert Notes.objects.get(user=user).my_notes == '<p>hello</p>'


class TestProfile:
    def test_get(self, auth_client, user):
        assert auth_client.get(reverse('profile')).status_code == 200
        assert GoogleAgenda.objects.filter(user=user).exists()

    def test_post_updates_user_and_agenda(self, auth_client, user):
        response = auth_client.post(reverse('profile'), {
            'agenda_id': 'https://calendar.google.com/calendar/embed?src=a%40b.com&ctz=UTC',
            'username': 'alice', 'first_name': 'Al', 'last_name': 'Ice',
        })
        assert response.status_code == 302
        user.refresh_from_db()
        assert user.first_name == 'Al'
        assert GoogleAgenda.objects.get(user=user).agenda_clean == 'src=a@b.com&ctz=UTC'

    def test_invalid_post_rerenders(self, auth_client):
        response = auth_client.post(reverse('profile'), {'agenda_id': '', 'username': ''})
        assert response.status_code == 200


class TestDeleteAccount:
    def test_get_shows_confirmation(self, auth_client):
        assert auth_client.get(reverse('delete_account')).status_code == 200

    def test_post_deletes_and_logs_out(self, auth_client, user):
        response = auth_client.post(reverse('delete_account'))
        assert response.status_code == 302
        assert not User.objects.filter(pk=user.pk).exists()
        assert '_auth_user_id' not in auth_client.session


def test_set_language(client):
    response = client.post(reverse('set_language'), {'language': 'pt-br', 'next': '/'})
    assert response.status_code == 302
    assert response.cookies['django_language'].value == 'pt-br'
