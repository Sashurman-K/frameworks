from django import forms

from students.models import Student
from .models import Category, Confirmation


class SearchForm(forms.Form):
    q = forms.CharField(label="Название, студент или категория",
                        max_length=200,
                        required=False)
    category = forms.ModelChoiceField(
        label="Категория", queryset=Category.objects.all(), required=False,
        empty_label="Все категории",
    )
    student = forms.ModelChoiceField(
        label="Студент", queryset=Student.objects.all(), required=False,
        empty_label="Все студенты",
    )
    status = forms.ChoiceField(label="Статус", required=False, choices=[
        ("", "Все статусы"), *Confirmation.Status.choices,
        ("Без статуса", "Без статуса"),
    ])
    sort = forms.ChoiceField(label="Порядок", required=False, choices=[
        ("newest", "Сначала новые"), ("title", "По названию"),
        ("student", "По студенту и названию"), ("points", "По баллам"),
    ])
    title_only = forms.BooleanField(label="Искать только в названии",
                                    required=False)
    exclude_rejected = forms.BooleanField(label="Скрыть отклонённые",
                                          required=False)


class ApplicationForm(forms.Form):
    student = forms.ModelChoiceField(
        label="Студент", queryset=Student.objects.all())
    category = forms.ModelChoiceField(label="Категория",
                                      queryset=Category.objects.all())
    title = forms.CharField(label="Название достижения", max_length=200)
