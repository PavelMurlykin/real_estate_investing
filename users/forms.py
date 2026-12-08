import logging

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordResetForm,
    UserChangeForm,
    UserCreationForm,
)
from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage
from django.urls import reverse

from .utils import normalize_phone_number

User = get_user_model()
logger = logging.getLogger(__name__)


class ApplicationPasswordResetForm(PasswordResetForm):
    """Use Django's reset tokens with the application's plain-text email."""

    def send_mail(
        self, subject_template_name, email_template_name, context,
        from_email, to_email, html_email_template_name=None,
    ):
        """Send the reset URL for the React password flow."""
        reset_path = reverse('users:password_reset_confirm', kwargs={
            'uidb64': context['uid'], 'token': context['token'],
        })
        protocol, domain = context['protocol'], context['domain']
        reset_url = f'{protocol}://{domain}{reset_path}'
        site_name = context['site_name']
        body = (
            'Вы получили это письмо, потому что был запрошен сброс пароля '
            f'для аккаунта на сайте {site_name}.\n\n'
            f'Перейдите по ссылке, чтобы задать новый пароль:\n{reset_url}\n\n'
            'Если вы не запрашивали смену пароля, просто проигнорируйте это письмо.\n'
        )
        subject = ''.join(f'Сброс пароля на {site_name}'.splitlines())
        message = EmailMessage(subject, body, from_email, [to_email])
        try:
            message.send()
        except Exception:
            logger.exception('Failed to send password reset email to user %s', context['user'].pk)


class UserRegistrationForm(UserCreationForm):
    """Описание класса UserRegistrationForm.

    Инкапсулирует данные и поведение, необходимые для работы компонента
    в данном модуле.
    """

    class Meta(UserCreationForm.Meta):
        """Описание служебного класса Meta.

        Определяет метаданные и параметры конфигурации для родительского
        класса Django.
        """

        model = User
        fields = (
            'first_name',
            'last_name',
            'email',
            'phone_number',
            'is_real_estate_agent',
            'agency_name',
        )

    def clean_email(self):
        """Описание метода clean_email.

        Валидирует и нормализует входные данные перед сохранением.

        Возвращает:
            Any: Возвращает очищенные данные или значение поля в зависимости
        от контекста.
        """
        return self.cleaned_data['email'].strip().lower()

    def clean_phone_number(self):
        """Описание метода clean_phone_number.

        Валидирует и нормализует входные данные перед сохранением.

        Возвращает:
            Any: Возвращает очищенные данные или значение поля в зависимости
        от контекста.
        """
        phone_number = normalize_phone_number(
            self.cleaned_data['phone_number']
        )
        if not phone_number:
            raise ValidationError('Введите корректный номер телефона.')
        return phone_number

    def clean(self):
        """Описание метода clean.

        Валидирует и нормализует входные данные перед сохранением.

        Возвращает:
            Any: Возвращает очищенные данные или значение поля в зависимости
        от контекста.
        """
        cleaned_data = super().clean()
        is_agent = cleaned_data.get('is_real_estate_agent')
        agency_name = (cleaned_data.get('agency_name') or '').strip()

        if is_agent and not agency_name:
            self.add_error(
                'agency_name',
                'Для агента недвижимости нужно указать название агентства.',
            )
        if not is_agent:
            cleaned_data['agency_name'] = ''

        return cleaned_data


class UserProfileForm(forms.ModelForm):
    """Описание класса UserProfileForm.

    Инкапсулирует данные и поведение, необходимые для работы компонента
    в данном модуле.
    """

    class Meta:
        """Описание служебного класса Meta.

        Определяет метаданные и параметры конфигурации для родительского
        класса Django.
        """

        model = User
        fields = (
            'first_name',
            'last_name',
            'email',
            'phone_number',
            'is_real_estate_agent',
            'agency_name',
        )

    def clean_email(self):
        """Описание метода clean_email.

        Валидирует и нормализует входные данные перед сохранением.

        Возвращает:
            Any: Возвращает очищенные данные или значение поля в зависимости
        от контекста.
        """
        return self.cleaned_data['email'].strip().lower()

    def clean_phone_number(self):
        """Описание метода clean_phone_number.

        Валидирует и нормализует входные данные перед сохранением.

        Возвращает:
            Any: Возвращает очищенные данные или значение поля в зависимости
        от контекста.
        """
        phone_number = normalize_phone_number(
            self.cleaned_data['phone_number']
        )
        if not phone_number:
            raise ValidationError('Введите корректный номер телефона.')
        return phone_number

    def clean(self):
        """Описание метода clean.

        Валидирует и нормализует входные данные перед сохранением.

        Возвращает:
            Any: Возвращает очищенные данные или значение поля в зависимости
        от контекста.
        """
        cleaned_data = super().clean()
        is_agent = cleaned_data.get('is_real_estate_agent')
        agency_name = (cleaned_data.get('agency_name') or '').strip()

        if is_agent and not agency_name:
            self.add_error(
                'agency_name',
                'Для агента недвижимости нужно указать название агентства.',
            )
        if not is_agent:
            cleaned_data['agency_name'] = ''

        return cleaned_data


class UserLoginForm(AuthenticationForm):
    """Описание класса UserLoginForm.

    Инкапсулирует данные и поведение, необходимые для работы компонента
    в данном модуле.
    """

    username = forms.CharField(label='Email или телефон')


class UserAdminCreationForm(UserCreationForm):
    """Описание класса UserAdminCreationForm.

    Инкапсулирует данные и поведение, необходимые для работы компонента
    в данном модуле.
    """

    class Meta(UserCreationForm.Meta):
        """Описание служебного класса Meta.

        Определяет метаданные и параметры конфигурации для родительского
        класса Django.
        """

        model = User
        fields = (
            'email',
            'first_name',
            'last_name',
            'phone_number',
            'is_real_estate_agent',
            'agency_name',
        )


class UserAdminChangeForm(UserChangeForm):
    """Описание класса UserAdminChangeForm.

    Инкапсулирует данные и поведение, необходимые для работы компонента
    в данном модуле.
    """

    class Meta(UserChangeForm.Meta):
        """Описание служебного класса Meta.

        Определяет метаданные и параметры конфигурации для родительского
        класса Django.
        """

        model = User
        fields = '__all__'
