from models import Achievement


def test_achievement_creation():
    """Проверка создания объекта Achievement."""
    ach = Achievement(1, 101, 2, "Победа в хакатоне")
    assert ach.id == 1
    assert ach.student_id == 101
    assert ach.category_id == 2
    assert ach.title == "Победа в хакатоне"


def test_achievement_to_dict():
    """Проверка преобразования Achievement в словарь."""
    ach = Achievement(1, 101, 2, "Победа в хакатоне")
    d = ach.to_dict()
    assert d["id"] == 1
    assert d["student_id"] == 101
    assert d["category_id"] == 2
    assert d["title"] == "Победа в хакатоне"


def test_achievement_from_dict():
    """Проверка создания Achievement из словаря."""
    data = {
        "id": 1,
        "student_id": 101,
        "category_id": 2,
        "title": "Победа в хакатоне",
    }
    ach = Achievement.from_dict(data)
    assert ach.id == 1
    assert ach.student_id == 101
    assert ach.category_id == 2
    assert ach.title == "Победа в хакатоне"
