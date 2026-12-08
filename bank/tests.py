from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase

from location.models import Region
from users.roles import MODERATOR_GROUP_NAME

from .models import (
    Bank,
    BankProgram,
    DeveloperMortgageProgram,
    KeyRate,
    MortgageProgram,
    MortgageProgramRegionalCreditLimit,
)


def test_bank_model_verbose_names():
    """Checks bank model and field labels."""
    expected_model_labels = {
        Bank: ('Банк', 'Банки'),
        MortgageProgram: (
            'Ипотечная программа',
            'Ипотечные программы',
        ),
        MortgageProgramRegionalCreditLimit: (
            'Региональный лимит ипотечной программы',
            'Региональные лимиты ипотечных программ',
        ),
        BankProgram: ('Программа банка', 'Программы банков'),
        DeveloperMortgageProgram: (
            'Ипотечная программа застройщика',
            'Ипотечные программы застройщиков',
        ),
        KeyRate: ('Ключевая ставка', 'Ключевые ставки'),
    }

    for model, expected_labels in expected_model_labels.items():
        expected_verbose_name, expected_verbose_name_plural = expected_labels

        assert model._meta.verbose_name == expected_verbose_name
        assert model._meta.verbose_name_plural == expected_verbose_name_plural

    assert str(Bank._meta.get_field('name').verbose_name) == 'Название'
    assert (
        str(BankProgram._meta.get_field('interest_rate').verbose_name)
        == 'Процентная ставка, %'
    )


def create_user_with_role(email, phone_number, group_name=None):
    """Create a test user and optionally add an application role group."""
    user = get_user_model().objects.create_user(
        email=email,
        password='password',
        phone_number=phone_number,
        first_name='Test',
        last_name='User',
    )
    if group_name:
        group, _created = Group.objects.get_or_create(name=group_name)
        user.groups.add(group)
    return user

class MortgageProgramCreditLimitTests(TestCase):
    """Проверяет лимиты кредита по льготным ипотечным программам."""

    def setUp(self):
        """Log in as moderator for catalog mutation tests."""
        self.client.force_login(
            create_user_with_role(
                'bank-moderator@example.com',
                '+79991000000',
                MODERATOR_GROUP_NAME,
            )
        )

    def test_preferential_mortgage_uses_program_credit_limit(self):
        """Проверяет базовый лимит кредита ипотечной программы."""
        program = MortgageProgram.objects.create(
            name='IT-ипотека',
            condition='Льготные условия',
            is_preferential=True,
            credit_limit=Decimal('9000000'),
        )

        self.assertEqual(
            program.get_credit_limit(),
            Decimal('9000000'),
        )

    def test_regular_mortgage_has_no_credit_limit(self):
        """Проверяет отсутствие лимита для нельготной программы."""
        program = MortgageProgram.objects.create(
            name='Стандартная',
            condition='Базовые условия',
            is_preferential=False,
            credit_limit=Decimal('5000000'),
        )

        self.assertIsNone(program.get_credit_limit())

    def test_regional_credit_limit_overrides_program_credit_limit(self):
        """Проверяет региональное исключение кредитного лимита."""
        program = MortgageProgram.objects.create(
            name='Семейная',
            condition='Льготные условия',
            is_preferential=True,
            credit_limit=Decimal('6000000'),
        )
        region = Region.objects.create(name='Москва', code='77')
        MortgageProgramRegionalCreditLimit.objects.create(
            mortgage_program=program,
            region=region,
            credit_limit=Decimal('12000000'),
        )

        self.assertEqual(
            program.get_credit_limit(region),
            Decimal('12000000'),
        )

    def test_program_credit_limit_is_used_without_regional_exception(self):
        """Проверяет базовый лимит при отсутствии регионального исключения."""
        program = MortgageProgram.objects.create(
            name='Семейная',
            condition='Льготные условия',
            is_preferential=True,
            credit_limit=Decimal('6000000'),
        )
        region = Region.objects.create(name='Татарстан', code='16')

        self.assertEqual(
            program.get_credit_limit(region),
            Decimal('6000000'),
        )
