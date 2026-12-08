from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User


class LoginForm(AuthenticationForm):
    username = forms.CharField(label='Логин', widget=forms.TextInput(
        attrs={'autocomplete': 'username', 'autofocus': True},
    ))


class EmailValidationMixin:
    def clean_email(self):
        email = self.cleaned_data['email'].strip()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Этот адрес уже связан с другой учётной записью.')
        return email


class RegisterForm(EmailValidationMixin, UserCreationForm):
    email = forms.EmailField(label='Электронная почта')

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'name', 'email')


class ProfileForm(EmailValidationMixin, forms.ModelForm):
    email = forms.EmailField(label='Электронная почта')

    class Meta:
        model = User
        fields = ('name', 'email')
