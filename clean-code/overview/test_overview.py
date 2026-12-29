from overview import overview


def test_months_in_order_with_a_star_for_the_busiest():
    names = ["2026-06-11-roof.txt", "2026-05-14-beer.txt", "2026-05-23-boards.txt"]
    assert overview(names) == ["2026-05: 2 *", "2026-06: 1"]


def test_two_busiest_months_get_a_star_each():
    assert overview(["2026-05-14-a.txt", "2026-06-11-b.txt"]) == ["2026-05: 1 *", "2026-06: 1 *"]


def test_names_without_a_date_come_last_and_get_no_star():
    names = ["manual.md", "recipes.md", "2026.txt", "2026-05-14-beer.txt"]
    assert overview(names) == ["2026-05: 1 *", "no date: 3"]
    assert overview(names[2:]) == ["2026-05: 1 *", "no date: 1"]


def test_only_names_without_a_date():
    assert overview(["manual.md"]) == ["no date: 1"]


def test_nothing():
    assert overview([]) == []
