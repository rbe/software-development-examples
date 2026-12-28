from fee_ai import late_fee


def test_on_time():
    assert late_fee(3) == 0


def test_a_little_late():
    assert late_fee(16) == 150


def test_late():
    assert late_fee(20) > 0


def test_very_late():
    assert late_fee(100) == 500
