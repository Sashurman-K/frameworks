from django import forms

from db import repository


class SearchForm(forms.Form):
    q = forms.CharField(
        label="Название, студент или категория", max_length=200,
        required=False,
    )
    category = forms.TypedChoiceField(
        label="Категория", coerce=int, empty_value=None, required=False,
    )
    status = forms.ChoiceField(label="Статус", required=False, choices=[
        ("", "Все статусы"), ("Подтверждено", "Подтверждено"),
        ("На проверке", "На проверке"), ("Отклонено", "Отклонено"),
        ("Без статуса", "Без статуса"),
    ])

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].choices = [("", "Все категории")] + [
            (item["id"], item["name"])
            for item in repository.select("categories")
        ]


class ApplicationForm(forms.Form):
    student = forms.TypedChoiceField(label="Студент", coerce=int)
    category = forms.TypedChoiceField(label="Категория", coerce=int)
    title = forms.CharField(
        label="Название достижения", max_length=200,
        widget=forms.TextInput(attrs={
            "placeholder": "Например, участие в научной конференции",
        }),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["student"].choices = [("", "Выберите студента")] + [
            (item["id"], f'{item["name"]} — {item["group"]}')
            for item in repository.students()
        ]
        self.fields["category"].choices = [("", "Выберите категорию")] + [
            (item["id"], item["name"])
            for item in repository.select("categories")
        ]
