import os

from models import Achievement, Category, Confirmation, Student
from storage import load_data, save_data
from utils import validate_non_empty

STUDENTS_FILE = os.path.join("data", "students.json")
CATEGORIES_FILE = os.path.join("data", "categories.json")
ACHIEVEMENTS_FILE = os.path.join("data", "achievements.json")
CONFIRMATIONS_FILE = os.path.join("data", "confirmations.json")


def main():
    students = load_data(STUDENTS_FILE, Student)
    categories = load_data(CATEGORIES_FILE, Category)
    achievements = load_data(ACHIEVEMENTS_FILE, Achievement)
    confirmations = load_data(CONFIRMATIONS_FILE, Confirmation)

    while True:
        print("\n=== СИСТЕМА УЧЕТА ДОСТИЖЕНИЙ СТУДЕНТОВ ===")
        print("1. Посмотреть всех студентов")
        print("2. Добавить студента")
        print("3. Посмотреть все категории")
        print("4. Добавить категорию")
        print("5. Добавить достижение")
        print("6. Посмотреть достижения студента")
        print("7. Выйти")

        choice = input("Выберите действие: ").strip()

        if choice == "1":
            if not students:
                print("Список студентов пуст.")
            for s in students:
                print(s)

        elif choice == "2":
            try:
                name = validate_non_empty(
                    input("Имя студента: "), "Имя"
                )
                group = validate_non_empty(
                    input("Группа: "), "Группа"
                )
                new_id = len(students) + 1
                student = Student(new_id, name, group)
                students.append(student)
                save_data(STUDENTS_FILE, students)
                print("Студент успешно добавлен!")
            except ValueError as e:
                print(f"Ошибка: {e}")

        elif choice == "3":
            if not categories:
                print("Список категорий пуст.")
            for c in categories:
                print(c)

        elif choice == "4":
            try:
                name = validate_non_empty(
                    input("Название категории: "), "Название"
                )
                desc = input("Описание (опционально): ").strip()
                c_id = len(categories) + 1
                category = Category(c_id, name, desc)
                categories.append(category)
                save_data(CATEGORIES_FILE, categories)
                print("Категория успешно добавлена!")
            except ValueError as e:
                print(f"Ошибка: {e}")

        elif choice == "5":
            if not students:
                print("Сначала добавьте хотя бы одного студента!")
                continue
            if not categories:
                print("Сначала добавьте хотя бы одну категорию!")
                continue
            try:
                s_id = int(input("Введите ID студента: "))
                if not any(s.id == s_id for s in students):
                    print("Студент с таким ID не найден.")
                    continue

                c_id = int(input("Введите ID категории: "))
                if not any(c.id == c_id for c in categories):
                    print("Категория с таким ID не найдена.")
                    continue

                title = validate_non_empty(
                    input("Название достижения: "), "Название"
                )

                a_id = len(achievements) + 1
                achievement = Achievement(
                    a_id, s_id, c_id, title
                )
                achievements.append(achievement)
                save_data(ACHIEVEMENTS_FILE, achievements)

                # Добавляем подтверждение
                conf_id = len(confirmations) + 1
                confirmation = Confirmation(
                    conf_id, a_id, status="Подтверждено", points=10
                )
                confirmations.append(confirmation)
                save_data(CONFIRMATIONS_FILE, confirmations)

                print("Достижение добавлено!")
            except ValueError as e:
                print(f"Ошибка: {e}")

        elif choice == "6":
            try:
                s_id = int(input("Введите ID студента: "))
                user_achievements = [
                    a for a in achievements if a.student_id == s_id
                ]
                if not user_achievements:
                    print("У этого студента нет достижений.")
                for a in user_achievements:
                    category = next(
                        (c for c in categories if c.id == a.category_id),
                        None,
                    )
                    cat_name = (
                        category.name if category else "Без категории"
                    )
                    conf = next(
                        (
                            c
                            for c in confirmations
                            if c.achievement_id == a.id
                        ),
                        None,
                    )
                    print(
                        f"[{a.id}] '{a.title}' | Категория: {cat_name} | "
                        f"{conf if conf else 'Без статуса'}"
                    )
            except ValueError:
                print("Некорректный ID.")

        elif choice == "7":
            print("Завершение работы.")
            break


if __name__ == "__main__":
    main()
