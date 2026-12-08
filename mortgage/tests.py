from datetime import date
from decimal import Decimal
from io import BytesIO
import re
from zipfile import ZipFile

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from location.models import City, District, Region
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
from trench_mortgage.calculations import build_saved_trench_calculation_data
from trench_mortgage.models import Trench, TrenchMortgageCalculation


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


def create_property_for_calculator_prefill():
    """Create a property with related catalog records for prefill tests."""
    region = Region.objects.create(name='Prefill Region', code='PREF')
    city = City.objects.create(name='Prefill City', region=region)
    district = District.objects.create(name='Prefill District', city=city)
    developer = Developer.objects.create(name='Prefill Developer')
    estate_type = RealEstateType.objects.create(name='Prefill Apartment')
    estate_class = RealEstateClass.objects.create(
        name='Prefill Comfort',
        weight=Decimal('1.00'),
    )
    real_estate_complex = RealEstateComplex.objects.create(
        name='Prefill Complex',
        developer=developer,
        district=district,
        real_estate_class=estate_class,
        real_estate_type=estate_type,
    )
    building = RealEstateComplexBuilding.objects.create(
        number='A',
        real_estate_complex=real_estate_complex,
    )
    layout = ApartmentLayout.objects.create(name='Prefill Layout')
    decoration = ApartmentDecoration.objects.create(name='Prefill Decoration')
    return Property.objects.create(
        apartment_number='705',
        building=building,
        decoration=decoration,
        layout=layout,
        area=Decimal('48.50'),
        floor=7,
        property_cost=Decimal('8500000.00'),
    )


class MortgageCalculatorViewTests(TestCase):
    """Описание класса MortgageCalculatorViewTests.

    Инкапсулирует данные и поведение, необходимые для работы компонента
    в данном модуле.
    """

    def setUp(self):
        """Описание метода setUp.

        Выполняет прикладную операцию текущего модуля.

        Возвращает:
            Any: Тип результата определяется вызывающим кодом.
        """
        self.property = self._create_property(cost=Decimal('5000000.00'))
        self.user = create_user_with_role(
            'mortgage-user@example.com',
            '+79993000000',
        )
        self.client.force_login(self.user)


    def _create_property(
        self,
        cost: Decimal,
        city_name='Город 1',
        complex_name='ЖК Тест',
    ) -> Property:
        """Описание метода _create_property.

        Выполняет прикладную операцию текущего модуля.

        Аргументы:
            cost: Входной параметр, влияющий на работу метода.

        Возвращает:
            Any: Тип результата определяется вызывающим кодом.
        """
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
            map_link='https://maps.example.com/complex',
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
            property_cost=cost,
        )


    def _create_trench_calculation(
        self,
        property_obj=None,
        user=None,
    ) -> TrenchMortgageCalculation:
        if property_obj is None:
            property_obj = self.property
        if user is None:
            user = self.user

        calculation = TrenchMortgageCalculation.objects.create(
            user=user,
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


    def _extract_docx_text(self, content):
        """Возвращает текстовую часть DOCX-файла из HTTP-ответа."""
        document_xml = self._extract_docx_document_xml(content)
        return re.sub(r'<[^>]+>', '', document_xml)

    def _extract_docx_document_xml(self, content):
        """Возвращает XML тела Word-документа."""
        with ZipFile(BytesIO(content)) as archive:
            return archive.read('word/document.xml').decode('utf-8')


    def test_saved_trench_calculation_keeps_each_trench_overpayment_positive(
        self,
    ):
        """Calculate saved tranche overpayment for the full repayment term."""
        calculation = self._create_trench_calculation()

        calculation_data = build_saved_trench_calculation_data(calculation)

        self.assertGreater(calculation_data['trenches'][0]['overpayment'], 0)
        self.assertGreater(calculation_data['trenches'][1]['overpayment'], 0)
        self.assertAlmostEqual(
            calculation_data['trenches'][0]['overpayment'],
            3_285_212.8,
            places=1,
        )


    def test_word_payment_month_label_uses_russian_plural_forms(self):
        """Check Word report wording for single and multiple payment months."""
        response = self.client.post(
            reverse('api_v1:unsaved_trench_export_word'),
            {
                'parameters': {
                    'propertyCost': '5000000', 'initialPaymentDate': '2026-01-01',
                    'initialPaymentUnit': 'percent', 'initialPaymentValue': '20',
                    'mortgageTermMonths': 8, 'annualRate': '12',
                    'trenches': [
                        {'date': '2026-01-01', 'amountUnit': 'percent', 'amountValue': '10', 'annualRate': '12'},
                        {'date': '2026-02-01', 'amountUnit': 'percent', 'amountValue': '10', 'annualRate': '12'},
                        {'date': '2026-04-01', 'amountUnit': 'rubles', 'amountValue': None, 'annualRate': '12'},
                    ],
                },
            },
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        document_text = self._extract_docx_text(response.content)
        self.assertIn(
            'Ежемесячный платеж на 1 месяц (до 01.01.2026)',
            document_text,
        )
        self.assertIn(
            'Ежемесячный платеж на 2 месяца (до 01.03.2026)',
            document_text,
        )
        self.assertIn(
            'Ежемесячный платеж на 5 месяцев (до 01.08.2026)',
            document_text,
        )


    def test_property_cost_api_returns_cost_from_database(self):
        """Описание метода test_property_cost_api_returns_cost_from_database.

        Проверяет ожидаемое поведение сценария в рамках автоматического
        теста.

        Возвращает:
            None: Тест завершится ошибкой при нарушении ожидаемого
        поведения.
        """
        url = reverse(
            'mortgage:property_cost_api', kwargs={'pk': self.property.pk}
        )

        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(
            set(payload),
            {
                'id',
                'region_location_id',
                'district_location_id',
                'locality_id',
                'financial_region_id',
                'property_cost',
                'city_id',
                'district_id',
                'developer_id',
                'complex_id',
                'building_id',
                'apartment_number',
                'area',
                'layout_id',
                'floor',
                'decoration_id',
            },
        )
        self.assertEqual(payload['property_cost'], '5000000.00')
        self.assertEqual(
            payload['city_id'],
            self.property.building.real_estate_complex.district.city.pk,
        )
        self.assertEqual(
            payload['building_id'],
            self.property.building.pk,
        )
        self.assertEqual(payload['apartment_number'], '101')

    def test_property_cost_api_rejects_post(self):
        """The property cost API should be read-only."""
        url = reverse(
            'mortgage:property_cost_api', kwargs={'pk': self.property.pk}
        )

        response = self.client.post(url)

        self.assertEqual(response.status_code, 405)
