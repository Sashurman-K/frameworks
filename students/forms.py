from django import forms


class StudentForm(forms.Form):
    name = forms.CharField(
        label="ФИО студента", max_length=150,
        widget=forms.TextInput(attrs={
            "placeholder": "Иванов Иван Иванович", "autocomplete": "name",
        }),
    )
    group = forms.CharField(
        label="Учебная группа", max_length=50,
        widget=forms.TextInput(attrs={"placeholder": "ЭФБО-02-24"}),
    )
