import pytest

from services.co_ordinate_conversion import xy2irishgrid, xy2latlon


@pytest.mark.parametrize('x, y, expected', [
    (297606, 432070, 'C 97606 32070'),
    (333000, 374000, 'J 33000 74000'),
    (97606, 32070, 'V 97606 32070'),
    (1234567, 32070, 'Not in IRE'),
])
def test_xy2irishgrid(x, y, expected):
    assert xy2irishgrid(x, y) == expected


def test_xy2latlon_matches_known_point():
    assert xy2latlon(297606, 432070) == (55.126242, -6.470703)
