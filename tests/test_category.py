from models import Category


def test_category_creation():
    """Проверка создания объекта Category."""
    category = Category(1, "Наука", "Научно-исследовательская деятельность")
    assert category.id == 1
    assert category.name == "Наука"
    assert category.description == "Научно-исследовательская деятельность"


def test_category_creation_optional_description():
    """Проверка создания Category без описания."""
    category = Category(2, "Спорт")
    assert category.id == 2
    assert category.name == "Спорт"
    assert category.description == ""


def test_category_to_dict():
    """Проверка сериализации Category в словарь."""
    category = Category(1, "Учеба", "Отличная успеваемость")
    d = category.to_dict()
    assert d["id"] == 1
    assert d["name"] == "Учеба"
    assert d["description"] == "Отличная успеваемость"


def test_category_from_dict():
    """Проверка десериализации Category из словаря."""
    data = {
        "id": 3,
        "name": "Волонтерство",
        "description": "Участие в социальных проектах",
    }
    category = Category.from_dict(data)
    assert category.id == 3
    assert category.name == "Волонтерство"
    assert category.description == "Участие в социальных проектах"


def test_category_str():
    """Проверка строкового представления Category."""
    category = Category(1, "Культура", "Творческая деятельность")
    assert str(category) == "[1] Культура (Творческая деятельность)"
