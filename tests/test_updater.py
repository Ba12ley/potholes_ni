from datetime import datetime, timezone

import pytest

from updater import next_run


@pytest.mark.parametrize('now, expected', [
    ('2026-12-30T10:00', '2027-01-01T03:00'),
    ('2027-01-01T01:00', '2027-01-01T03:00'),
    ('2027-01-01T03:00', '2027-02-01T03:00'),
    ('2027-01-15T12:00', '2027-02-01T03:00'),
])
def test_next_run_is_3am_on_the_next_first_of_month(now, expected):
    utc = lambda s: datetime.fromisoformat(s).replace(tzinfo=timezone.utc)
    assert next_run(utc(now)) == utc(expected)
