from django import forms

from .models import Student


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ("name", "group")
        widgets = {
            "name": forms.TextInput(attrs={
                "placeholder": "Иванов Иван Иванович", "autocomplete": "name",
                "class": "form-control",
            }),
            "group": forms.TextInput(attrs={
                "placeholder": "ЭФБО-02-24", "class": "form-control",
            }),
        }

    def clean_name(self):
        return " ".join(self.cleaned_data["name"].split())

    def clean_group(self):
        return " ".join(self.cleaned_data["group"].split())
