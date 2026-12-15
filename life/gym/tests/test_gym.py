import pytest
from django.contrib.auth.models import User
from django.urls import reverse

from life.gym.models import Exercise, ProgramExercise, TrainingProgram
from life.gym.services import group_exercises_by_group

G = ProgramExercise.GroupChoices


@pytest.mark.parametrize('url,expected', [
    ('https://youtube.com/watch?v=abc123&t=10', 'https://www.youtube-nocookie.com/embed/abc123'),
    ('https://www.youtube.com/shorts/xyz789?feature=share', 'https://www.youtube-nocookie.com/embed/xyz789'),
    ('https://youtu.be/qwe456?si=foo', 'https://www.youtube-nocookie.com/embed/qwe456'),
    ('https://vimeo.com/1', 'https://vimeo.com/1'),
    ('', ''),
])
def test_embed_url(url, expected):
    assert Exercise(name='x', video_url=url).embed_url == expected


@pytest.fixture
def program(user):
    program = TrainingProgram.objects.create(user=user, name='Plan A')
    squat = Exercise.objects.create(name='Squat')
    stretch = Exercise.objects.create(name='Stretch')
    release = Exercise.objects.create(name='Foam roll')
    for ex, group, order in [(squat, G.STRENGTH, 1), (stretch, G.STRETCHING, 2),
                             (release, G.RELEASE, 3), (squat, G.STRENGTH, 0)]:
        ProgramExercise.objects.create(program=program, exercise=ex, group=group, order=order,
                                       sets=3, repetitions_or_time=10)
    return program


@pytest.mark.django_db
def test_str_methods(program):
    assert str(program) == 'Alice Smith - Plan A'
    assert str(ProgramExercise.objects.first()) == 'Squat-Plan A'


@pytest.mark.django_db
def test_group_exercises_by_group_orders_groups_and_items(program):
    programs = TrainingProgram.objects.filter(pk=program.pk)
    group_exercises_by_group(programs)
    grouped = programs[0].grouped_exercises
    assert list(grouped) == ['Release', 'Stretching', 'Strength']
    assert [pe.order for pe in grouped['Strength']] == [0, 1]


@pytest.mark.django_db
class TestViews:
    def test_programs_shows_own_active(self, auth_client, program, other_user):
        TrainingProgram.objects.create(user=other_user, name='Other')
        TrainingProgram.objects.create(user=program.user, name='Old', active=False)
        response = auth_client.get(reverse('gym'))
        assert response.status_code == 200
        assert [p.name for p in response.context['training_programs']] == ['Plan A']
        assert 'Squat' in response.content.decode()

    def test_clients_programs_requires_staff(self, auth_client):
        response = auth_client.get(reverse('clients_programs'))
        assert response.status_code == 302

    def test_clients_programs_for_staff(self, staff_client, program):
        response = staff_client.get(reverse('clients_programs'))
        assert response.status_code == 200
        users = list(response.context['users_training_programs'])
        assert users == [User.objects.get(username='alice')]


@pytest.mark.django_db
def test_admin_save_related_renumbers_exercises(staff_client, program):
    url = reverse('admin:gym_trainingprogram_change', args=[program.pk])
    page = staff_client.get(url)
    assert page.status_code == 200
    formset = page.context['inline_admin_formsets'][0].formset
    data = {'user': program.user.pk, 'name': 'Plan A', 'active': 'on'}
    prefix = formset.prefix
    data.update({f'{prefix}-TOTAL_FORMS': len(formset.forms), f'{prefix}-INITIAL_FORMS': len(formset.forms),
                 f'{prefix}-MIN_NUM_FORMS': 0, f'{prefix}-MAX_NUM_FORMS': 1000})
    for i, form in enumerate(formset.forms):
        pe = form.instance
        data.update({f'{prefix}-{i}-id': pe.pk, f'{prefix}-{i}-program': program.pk,
                     f'{prefix}-{i}-exercise': pe.exercise_id, f'{prefix}-{i}-group': pe.group,
                     f'{prefix}-{i}-order': pe.order, f'{prefix}-{i}-color': '',
                     f'{prefix}-{i}-sets': pe.sets, f'{prefix}-{i}-repetitions_or_time': pe.repetitions_or_time,
                     f'{prefix}-{i}-unit': pe.unit, f'{prefix}-{i}-load': ''})
    response = staff_client.post(url, data)
    assert response.status_code == 302, response.context and response.context['adminform'].form.errors
    ordered = ProgramExercise.objects.filter(program=program).order_by('order')
    assert [(pe.group, pe.order) for pe in ordered] == [
        (G.RELEASE, 1), (G.STRETCHING, 2), (G.STRENGTH, 3), (G.STRENGTH, 4)]
