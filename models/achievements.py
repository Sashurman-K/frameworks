class Achievement:
    """Модель достижения."""

    def __init__(
        self,
        achievement_id: int,
        student_id: int,
        category_id: int,
        title: str,
    ):
        self.id = achievement_id
        self.student_id = student_id
        self.category_id = category_id
        self.title = title

    def to_dict(self) -> dict:
        """Преобразует объект в словарь."""
        return {
            "id": self.id,
            "student_id": self.student_id,
            "category_id": self.category_id,
            "title": self.title,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Achievement":
        """Создает объект Achievement из словаря."""
        return cls(
            achievement_id=data["id"],
            student_id=data["student_id"],
            category_id=data["category_id"],
            title=data["title"],
        )

    def __str__(self) -> str:
        return (
            f"[{self.id}] '{self.title}' (ID категории: {self.category_id})"
        )
