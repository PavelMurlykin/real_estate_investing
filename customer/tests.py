import re
from datetime import date
from decimal import Decimal
from io import BytesIO
from zipfile import ZipFile

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from bank.models import MortgageProgram
from location.models import City, District, Region
from mortgage.models import MortgageCalculation
from property.models import (
    ApartmentDecoration,
    ApartmentLayout,
    Developer,
    Property,
    RealEstateClass,
    RealEstateComplex,
    RealEstateComplexBuilding,
    RealEstateType,
)
from trench_mortgage.models import Trench, TrenchMortgageCalculation

from .forms import CustomerForm
from .models import Customer, CustomerCalculation, CustomerTrenchCalculation


class CustomerFormTests(TestCase):
    def test_new_customers_are_active_by_default(self):
        form = CustomerForm(data={'first_name': 'Test'})

        self.assertTrue(form.is_valid(), form.errors.as_json())
        self.assertIs(form.instance.is_active, True)

    def test_has_owned_property_accepts_optional_boolean_values(self):
        cases = (
            ('unknown', None),
            ('', None),
            ('true', True),
            ('false', False),
        )

        for value, expected in cases:
            with self.subTest(value=value):
                form = CustomerForm(
                    data={
                        'first_name': 'Test',
                        'has_owned_property': value,
                    }
                )

                self.assertTrue(form.is_valid(), form.errors.as_json())
                self.assertIs(form.cleaned_data['has_owned_property'], expected)
                self.assertIs(form.instance.has_owned_property, expected)

    def test_has_owned_property_uses_three_radio_choices(self):
        form = CustomerForm()

        self.assertEqual(
            list(form.fields['has_owned_property'].choices),
            [('true', 'Да'), ('false', 'Нет'), ('unknown', 'Не указано')],
        )
        self.assertEqual(
            form.fields['has_owned_property'].widget.__class__.__name__,
            'RadioSelect',
        )

    def test_programs_include_preferential_and_regular_programs(self):
        regular_program = MortgageProgram.objects.create(
            name='Стандартная',
            condition='Базовые условия',
            is_preferential=False,
        )
        preferential_program = MortgageProgram.objects.create(
            name='Семейная',
            condition='Льготные условия',
            is_preferential=True,
        )

        form = CustomerForm()

        self.assertEqual(
            form.fields['preferential_programs'].label,
            'Доступные программы',
        )
        self.assertIn(
            regular_program,
            form.fields['preferential_programs'].queryset,
        )
        self.assertIn(
            preferential_program,
            form.fields['preferential_programs'].queryset,
        )
        self.assertEqual(
            form.fields['preferential_programs'].widget.__class__.__name__,
            'CheckboxSelectMultiple',
        )

    def test_multiselect_customer_fields_use_checkboxes(self):
        form = CustomerForm()

        self.assertEqual(
            form.fields['desired_layouts'].widget.__class__.__name__,
            'CheckboxSelectMultiple',
        )
        self.assertEqual(
            form.fields['cardinal_directions'].widget.__class__.__name__,
            'CheckboxSelectMultiple',
        )

    def test_cardinal_directions_are_selected_from_code_choices(self):
        form = CustomerForm(
            data={
                'first_name': 'Test',
                'cardinal_directions': [
                    Customer.CARDINAL_DIRECTION_NORTH,
                    Customer.CARDINAL_DIRECTION_EAST,
                ],
            }
        )

        self.assertTrue(form.is_valid(), form.errors.as_json())
        self.assertEqual(
            form.cleaned_data['cardinal_directions'],
            'Север, Восток',
        )
        self.assertEqual(form.instance.cardinal_directions, 'Север, Восток')

    def test_cardinal_directions_initial_values_are_split_for_checkboxes(self):
        customer = Customer(cardinal_directions='Север, Восток')

        form = CustomerForm(instance=customer)

        self.assertEqual(
            form.initial['cardinal_directions'],
            ['Север', 'Восток'],
        )


class CustomerDeleteViewTests(TestCase):
    """Проверяет удаление клиента из списка клиентов."""

    def setUp(self):
        """Подготавливает пользователя для тестов удаления клиента."""
        user_model = get_user_model()
        self.user = user_model.objects.create_user(
            email='delete-agent@example.com',
            password='password',
            phone_number='+79990000002',
            first_name='Agent',
            last_name='User',
        )
        self.client.force_login(self.user)

    def _create_user(self, email, phone_number):
        """Create a regular test user."""
        return get_user_model().objects.create_user(
            email=email,
            password='password',
            phone_number=phone_number,
            first_name='Agent',
            last_name='User',
        )


    def _create_property(
        self,
        city_name='Город 1',
        complex_name='ЖК Тест',
    ) -> Property:
        """Создает объект недвижимости для ипотечного расчета."""
        suffix = Region.objects.count() + 1
        region = Region.objects.create(
            name=f'Регион {suffix}', code=f'R{suffix}'
        )
        city = City.objects.create(name=city_name, region=region)
        district = District.objects.create(
            name=f'Район {suffix}', city=city
        )
        developer = Developer.objects.create(name=f'Застройщик {suffix}')
        estate_type = RealEstateType.objects.create(name=f'Квартира {suffix}')
        estate_class = RealEstateClass.objects.create(
            name=f'Комфорт {suffix}', weight=Decimal('1.00')
        )
        complex_obj = RealEstateComplex.objects.create(
            name=complex_name,
            developer=developer,
            district=district,
            real_estate_class=estate_class,
            real_estate_type=estate_type,
        )
        building = RealEstateComplexBuilding.objects.create(
            number='1',
            real_estate_complex=complex_obj,
        )
        layout = ApartmentLayout.objects.create(name=f'1К {suffix}')
        decoration = ApartmentDecoration.objects.create(
            name=f'Без отделки {suffix}'
        )
        return Property.objects.create(
            apartment_number='101',
            building=building,
            decoration=decoration,
            layout=layout,
            area=Decimal('42.00'),
            floor=10,
            property_cost=Decimal('5000000.00'),
        )

    def _create_calculation(
        self,
        city_name='Город 1',
        complex_name='ЖК Тест',
        property_obj=None,
    ) -> MortgageCalculation:
        """Создает сохраненный ипотечный расчет."""
        property_obj = property_obj or self._create_property(
            city_name=city_name,
            complex_name=complex_name,
        )
        return MortgageCalculation.objects.create(
            user=self.user,
            property=property_obj,
            base_property_cost=Decimal('5000000.00'),
            initial_payment_percent=Decimal('20.00'),
            initial_payment_date=date(2026, 1, 1),
            mortgage_term=240,
            annual_rate=Decimal('12.00'),
            has_grace_period=False,
            final_property_cost=Decimal('5000000.00'),
            main_payments_count=240,
            mortgage_end_date=date(2046, 1, 1),
            main_monthly_payment=Decimal('55054.31'),
            total_loan_amount=Decimal('4000000.00'),
            total_overpayment=Decimal('9213034.40'),
        )

    def _create_trench_calculation(
        self,
        city_name='Город 1',
        complex_name='ЖК Транш',
        property_obj=None,
    ) -> TrenchMortgageCalculation:
        """Создает сохраненный траншевый ипотечный расчет."""
        property_obj = property_obj or self._create_property(
            city_name=city_name,
            complex_name=complex_name,
        )
        calculation = TrenchMortgageCalculation.objects.create(
            user=self.user,
            property=property_obj,
            base_property_cost=Decimal('5000000.00'),
            discount_markup_type='discount',
            discount_markup_value=Decimal('0.00'),
            final_property_cost=Decimal('5000000.00'),
            initial_payment_percent=Decimal('20.00'),
            initial_payment_date=date(2026, 1, 1),
            mortgage_term=240,
            annual_rate=Decimal('12.00'),
            trench_count=2,
            total_loan_amount=Decimal('4000000.00'),
            total_overpayment=Decimal('8500000.00'),
        )
        Trench.objects.create(
            calculation=calculation,
            trench_number=1,
            trench_date=date(2026, 1, 1),
            trench_percent=Decimal('50.00'),
            trench_amount=Decimal('2000000.00'),
            annual_rate=Decimal('12.00'),
            monthly_payment=Decimal('22021.72'),
            payments_count=12,
            remaining_debt=Decimal('2000000.00'),
        )
        Trench.objects.create(
            calculation=calculation,
            trench_number=2,
            trench_date=date(2027, 1, 1),
            trench_percent=Decimal('50.00'),
            trench_amount=Decimal('2000000.00'),
            annual_rate=Decimal('12.00'),
            monthly_payment=Decimal('44043.44'),
            payments_count=228,
            remaining_debt=Decimal('0.00'),
        )
        return calculation

    def _extract_docx_document_xml(self, content):
        """Возвращает XML тела Word-документа."""
        with ZipFile(BytesIO(content)) as archive:
            return archive.read('word/document.xml').decode('utf-8')

    def _extract_docx_text(self, content):
        """Возвращает текстовую часть Word-документа."""
        document_xml = self._extract_docx_document_xml(content)
        return re.sub(r'<[^>]+>', '', document_xml)


    def test_saved_calculations_word_export_single_uses_existing_report(self):
        """Проверяет Word-выгрузку одного расчета из карточки клиента."""
        customer = Customer.objects.create(
            user=self.user,
            first_name='Иван',
            last_name='Петров',
        )
        calculation = self._create_calculation()
        customer_calculation = CustomerCalculation.objects.create(
            customer=customer,
            calculation=calculation,
        )

        response = self.client.post(
            reverse(
                'customer:calculations_export_word',
                kwargs={'pk': customer.pk},
            ),
            {'calculations': [f'market:{customer_calculation.pk}']},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response['Content-Type'],
            (
                'application/vnd.openxmlformats-officedocument.'
                'wordprocessingml.document'
            ),
        )
        self.assertIn(
            'attachment; filename="mortgage_calculation.docx"',
            response['Content-Disposition'],
        )
        document_text = self._extract_docx_text(response.content)
        self.assertIn('Ипотека', document_text)
        self.assertIn(
            'Ежемесячный платеж на 240 месяцев (до 01.12.2045)',
            document_text,
        )

    def test_saved_calculations_word_export_groups_selected_rows(self):
        """Проверяет группировку нескольких расчетов в Word-отчете."""
        customer = Customer.objects.create(
            user=self.user,
            first_name='Иван',
            last_name='Петров',
        )
        first_property = self._create_property(complex_name='ЖК Первый')
        second_property = Property.objects.create(
            apartment_number='102',
            building=first_property.building,
            decoration=first_property.decoration,
            layout=first_property.layout,
            area=Decimal('48.00'),
            floor=11,
            property_cost=Decimal('5200000.00'),
        )
        first_calculation = self._create_calculation(
            property_obj=first_property
        )
        second_calculation = self._create_calculation(
            property_obj=first_property
        )
        second_calculation.mortgage_term = 120
        second_calculation.main_payments_count = 120
        second_calculation.mortgage_end_date = date(2036, 1, 1)
        second_calculation.main_monthly_payment = Decimal('60000.00')
        second_calculation.save()
        trench_calculation = self._create_trench_calculation(
            property_obj=second_property
        )
        other_complex_calculation = self._create_calculation(
            complex_name='ЖК Второй'
        )
        first_customer_calculation = CustomerCalculation.objects.create(
            customer=customer,
            calculation=first_calculation,
        )
        second_customer_calculation = CustomerCalculation.objects.create(
            customer=customer,
            calculation=second_calculation,
        )
        trench_customer_calculation = (
            CustomerTrenchCalculation.objects.create(
                customer=customer,
                calculation=trench_calculation,
            )
        )
        other_customer_calculation = CustomerCalculation.objects.create(
            customer=customer,
            calculation=other_complex_calculation,
        )

        response = self.client.post(
            reverse(
                'customer:calculations_export_word',
                kwargs={'pk': customer.pk},
            ),
            {
                'calculations': [
                    f'market:{first_customer_calculation.pk}',
                    f'market:{second_customer_calculation.pk}',
                    f'trench:{trench_customer_calculation.pk}',
                    f'market:{other_customer_calculation.pk}',
                ]
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            'customer_mortgage_calculations.docx',
            response['Content-Disposition'],
        )
        document_xml = self._extract_docx_document_xml(response.content)
        document_text = self._extract_docx_text(response.content)
        self.assertEqual(document_text.count('ЖК Первый'), 1)
        self.assertEqual(document_text.count('ЖК Второй'), 1)
        self.assertEqual(document_text.count('Рыночная ипотека'), 2)
        self.assertIn(
            'Ежемесячный платеж на 240 месяцев (до 01.12.2045)',
            document_text,
        )
        self.assertIn(
            'Ежемесячный платеж на 120 месяцев (до 01.12.2035)',
            document_text,
        )
        self.assertIn(
            'Ежемесячный платеж на 12 месяцев (до 01.12.2026)',
            document_text,
        )
        self.assertGreaterEqual(document_xml.count('w:type="page"'), 2)
        self.assertNotIn('</w:tbl><w:tbl>', document_xml)

    def test_saved_calculations_word_export_ignores_unavailable_links(self):
        """Проверяет, что чужие связи расчетов не попадают в отчет."""
        customer = Customer.objects.create(
            user=self.user,
            first_name='Иван',
            last_name='Петров',
        )
        other_user = self._create_user(
            'other-export-user@example.com',
            '+79990000006',
        )
        other_customer = Customer.objects.create(
            user=other_user,
            first_name='Петр',
            last_name='Сидоров',
        )
        other_calculation = MortgageCalculation.objects.create(
            user=other_user,
            property=self._create_property(complex_name='ЖК Чужой'),
            base_property_cost=Decimal('5000000.00'),
            initial_payment_percent=Decimal('20.00'),
            initial_payment_date=date(2026, 1, 1),
            mortgage_term=240,
            annual_rate=Decimal('12.00'),
            has_grace_period=False,
            final_property_cost=Decimal('5000000.00'),
            main_payments_count=240,
            mortgage_end_date=date(2046, 1, 1),
            main_monthly_payment=Decimal('55054.31'),
            total_loan_amount=Decimal('4000000.00'),
            total_overpayment=Decimal('9213034.40'),
        )
        other_customer_calculation = CustomerCalculation.objects.create(
            customer=other_customer,
            calculation=other_calculation,
        )

        response = self.client.post(
            reverse(
                'customer:calculations_export_word',
                kwargs={'pk': customer.pk},
            ),
            {'calculations': [f'market:{other_customer_calculation.pk}']},
        )

        self.assertRedirects(
            response,
            reverse('customer:detail', kwargs={'pk': customer.pk}),
        )
