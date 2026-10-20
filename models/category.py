class Category:
    """Модель категории достижений."""

    def __init__(self, category_id: int, name: str, description: str = ""):
        self.id = category_id
        self.name = name
        self.description = description

    def to_dict(self) -> dict:
        """Преобразует объект в словарь."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Category":
        """Создает объект Category из словаря."""
        return cls(
            category_id=data["id"],
            name=data["name"],
            description=data.get("description", ""),
        )

    def __str__(self) -> str:
        desc = f" ({self.description})" if self.description else ""
        return f"[{self.id}] {self.name}{desc}"
