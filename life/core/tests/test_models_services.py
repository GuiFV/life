import datetime

import pytest

from life.core import services
from life.core.models import Goal, GoogleAgenda, Notes

CALENDAR_IFRAME = (
    '<iframe src="https://calendar.google.com/calendar/embed?height=600&wkst=1'
    '&ctz=Europe%2FLisbon&src=alice%40gmail.com&color=%23039BE5" '
    'style="border:solid 1px #777" width="800"></iframe>'
)


class TestExtractSrcCtz:
    def test_keeps_only_src_and_ctz(self):
        assert services.extract_src_ctz(CALENDAR_IFRAME) == 'ctz=Europe/Lisbon&src=alice@gmail.com'

    def test_non_calendar_url_returns_empty(self):
        assert services.extract_src_ctz('https://example.com/?src=x') == ''

    def test_empty_string(self):
        assert services.extract_src_ctz('') == ''


@pytest.mark.django_db
class TestGoal:
    def make(self, user, **kw):
        data = dict(user=user, name='Trip', type=Goal.TRIP, effort=Goal.LOW,
                    start_date=datetime.date(2026, 1, 1), important=1, urgent=1)
        data.update(kw)
        return Goal.objects.create(**data)

    def test_matrix_is_important_times_urgent(self, user):
        goal = self.make(user, important=3, urgent=7)
        goal.refresh_from_db()
        assert goal.matrix == 21

    def test_matrix_recalculated_on_save(self, user):
        goal = self.make(user, important=2, urgent=2)
        goal.urgent = 9
        goal.save()
        goal.refresh_from_db()
        assert goal.matrix == 18

    def test_defaults_and_str(self, user):
        goal = self.make(user)
        goal.refresh_from_db()
        assert goal.area == Goal.PERSONAL
        assert goal.completed is False and goal.next is False
        assert str(goal) == 'Trip'


@pytest.mark.django_db
class TestGoogleAgenda:
    def test_save_fills_agenda_clean(self, user):
        agenda = GoogleAgenda.objects.create(user=user, agenda_id=CALENDAR_IFRAME)
        agenda.refresh_from_db()
        assert agenda.agenda_clean == 'ctz=Europe/Lisbon&src=alice@gmail.com'
        assert str(agenda) == "alice's Google agenda"


@pytest.mark.django_db
def test_notes_str(user):
    assert str(Notes.objects.create(user=user, my_notes='<p>hi</p>')) == "alice's Notes"
