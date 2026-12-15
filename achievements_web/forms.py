from django import forms

from students.models import Student
from .models import Achievement, Category, Confirmation


class SearchForm(forms.Form):
    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None and not user.is_staff:
            self.fields.pop("student")
            self.fields["sort"].choices = [
                choice for choice in self.fields["sort"].choices
                if choice[0] != "student"
            ]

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
    date_from = forms.DateField(label="Дата от", required=False,
                                widget=forms.DateInput(attrs={"type": "date"}))
    date_to = forms.DateField(label="Дата до", required=False,
                              widget=forms.DateInput(attrs={"type": "date"}))
    title_only = forms.BooleanField(label="Искать только в названии",
                                    required=False)
    exclude_rejected = forms.BooleanField(label="Скрыть отклонённые",
                                          required=False)

    def clean(self):
        data = super().clean()
        start, end = data.get("date_from"), data.get("date_to")
        if start and end and start > end:
            raise forms.ValidationError(
                "Дата начала периода должна быть не позже даты окончания.",
            )
        return data


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Achievement
        # Статус и баллы не принимаются от посетителя.
        fields = ("student", "category", "title", "achieved_on",
                  "description", "image")
        widgets = {
            "title": forms.TextInput(attrs={
                "placeholder": "Например, призовое место на олимпиаде",
            }),
            "achieved_on": forms.DateInput(format="%Y-%m-%d",
                                           attrs={"type": "date"}),
            "description": forms.Textarea(attrs={"rows": 4}),
            "image": forms.ClearableFileInput(attrs={
                "accept": "image/png,image/jpeg,image/webp",
            }),
        }
        help_texts = {
            "achieved_on": "Дата события. Будущие даты не принимаются.",
            "image": "PNG, JPEG или WebP, не более 5 МБ.",
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        if user is not None and not user.is_staff:
            # Не доверяем student из POST: владельца выбирает сервер.
            self.instance.student = Student.objects.filter(user=user).first()
            self.fields.pop("student")
        for field in self.fields.values():
            field.widget.attrs.setdefault("class", "form-control")

    def clean_title(self):
        title = " ".join(self.cleaned_data["title"].split())
        if len(title) < 3:
            raise forms.ValidationError("Введите название от 3 символов.")
        return title

    def clean(self):
        data = super().clean()
        if "student" not in self.fields and not self.instance.student_id:
            raise forms.ValidationError(
                "Учётная запись не связана со студентом. Обратитесь к администратору.",
            )
        return data

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if image and image.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Изображение должно быть не больше 5 МБ.")
        return image
