from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


class RegistrationForm(UserCreationForm):
    group = forms.CharField(label="Учебная группа", max_length=50)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "name", "email", "group")
        field_classes = UserCreationForm.Meta.field_classes

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if not email:
            raise forms.ValidationError("Укажите почту для восстановления пароля.")
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Эта почта уже используется.")
        return email


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("name", "email")

    def clean_email(self):
        email = self.cleaned_data["email"].strip()
        if not email:
            raise forms.ValidationError("Укажите электронную почту.")
        duplicates = User.objects.filter(email__iexact=email).exclude(
            pk=self.instance.pk,
        )
        if duplicates.exists():
            raise forms.ValidationError("Эта почта уже используется.")
        return email
