import pytest

from fee import late_fee


@pytest.mark.parametrize("days, expected", [
    (0, 0),
    (14, 0),
    (15, 50),
    (23, 450),
    (24, 500),
    (25, 500),
])
def test_late_fee(days, expected):
    assert late_fee(days) == expected
