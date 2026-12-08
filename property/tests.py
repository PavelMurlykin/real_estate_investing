import json
from decimal import Decimal
from io import StringIO

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from openpyxl import Workbook

from location.compatibility import canonical_legacy_location
from location.models import City, District, Region
from users.roles import (
    APPLICATION_ADMINISTRATOR_GROUP_NAME,
    MODERATOR_GROUP_NAME,
)

from .models import (
    ApartmentDecoration,
    ApartmentLayout,
    CompanyGroup,
    Developer,
    DeveloperRegion,
    Property,
    RealEstateClass,
    RealEstateComplex,
    RealEstateComplexBuilding,
    RealEstateType,
    WindowView,
)
from .services.developer_registry_client import DeveloperRegistrySourceItem
from .services.developer_registry_file_client import (
    FileDeveloperRegistryClient,
)
from .services.developer_registry_importer import (
    import_dom_rf_developers,
    normalize_developer_registry_item,
)


SIMPLE_GIF = (
    b'GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!'
    b'\xf9\x04\x01\x00\x00\x00\x00,\x00\x00\x00\x00\x01\x00\x01\x00'
    b'\x00\x02\x02L\x01\x00;'
)


def create_user_with_role(email, phone_number, group_name):
    """Create a test user assigned to one application role group."""
    user = get_user_model().objects.create_user(
        email=email,
        password='password',
        phone_number=phone_number,
        first_name='Test',
        last_name='User',
    )
    group, _created = Group.objects.get_or_create(name=group_name)
    user.groups.add(group)
    return user


def create_moderator(email, phone_number):
    """Create a test moderator user."""
    return create_user_with_role(email, phone_number, MODERATOR_GROUP_NAME)


def create_application_administrator(email, phone_number):
    """Create a test application administrator user."""
    return create_user_with_role(
        email,
        phone_number,
        APPLICATION_ADMINISTRATOR_GROUP_NAME,
    )


@pytest.mark.django_db
def test_developer_display_name_includes_company_group_when_available():
    """Developer selector label should include company group when present."""
    company_group = CompanyGroup.objects.create(name='ГК Север')
    developer = Developer.objects.create(
        name='Застройщик Север',
        company_group=company_group,
    )
    standalone_developer = Developer.objects.create(
        name='Самостоятельный застройщик'
    )

    assert (
        developer.get_display_name_with_company_group()
        == 'Застройщик Север (ГК Север)'
    )
    assert (
        standalone_developer.get_display_name_with_company_group()
        == 'Самостоятельный застройщик'
    )
    assert str(developer) == 'Застройщик Север'


@pytest.mark.django_db
def test_developer_region_links_developer_and_region_once():
    """DeveloperRegion should expose the developer-region M2M relation."""
    developer = Developer.objects.create(name='Regional Developer')
    region = Region.objects.create(name='Москва', code='77')

    link = DeveloperRegion.objects.create(
        developer=developer,
        region=region,
    )

    assert list(developer.regions.all()) == [region]
    assert list(region.developers.all()) == [developer]
    assert str(link) == 'Regional Developer - Москва'
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            DeveloperRegion.objects.create(
                developer=developer,
                region=region,
            )


class FakeDeveloperRegistryClient:
    """Test client returning prepared DOM.RF registry items."""

    def __init__(self, items):
        """Store prepared source items."""
        self.items = items

    def fetch_developers(self, region_codes=None, limit=None):
        """Yield prepared source items for importer tests."""
        yielded_count = 0
        selected_region_codes = set(str(code) for code in region_codes or ())
        for item in self.items:
            if (
                selected_region_codes
                and item.region_code not in selected_region_codes
            ):
                continue
            yield item
            yielded_count += 1
            if limit and yielded_count >= limit:
                return


def test_normalize_developer_registry_item_uses_known_dom_rf_aliases():
    """Registry normalization should map known source aliases."""
    record = normalize_developer_registry_item(
        {
            'devShortCleanNm': '  ООО  "Тестовый застройщик" ',
            'devLegalAddr': ' Санкт-Петербург, Невский пр., 1 ',
            'devFactAddr': ' Москва, Тверская, 2 ',
            'devInn': '  7812 345678 ',
            'devKpp': ' 781201001 ',
            'devOgrn': ' 1234567890123 ',
            'developerGroup': {'name': ' ГК Тест '},
        },
        region_code='78',
    )

    assert record.name == 'ООО "Тестовый застройщик"'
    assert record.company_group_name == 'ГК Тест'
    assert record.legal_address == 'Санкт-Петербург, Невский пр., 1'
    assert record.actual_address == 'Москва, Тверская, 2'
    assert record.taxpayer_identification_number == '7812345678'
    assert record.tax_registration_reason_code == '781201001'
    assert record.primary_state_registration_number == '1234567890123'
    assert record.source_regions == ('78',)


@pytest.mark.django_db
def test_import_dom_rf_developers_creates_groups_and_deduplicates_regions():
    """Importer should create company groups and deduplicate region rows."""
    canonical_legacy_location(Region.objects.create(name='Москва', code='77'))
    canonical_legacy_location(Region.objects.create(name='Санкт-Петербург', code='78'))
    client = FakeDeveloperRegistryClient(
        [
            DeveloperRegistrySourceItem(
                region_code='77',
                payload={
                    'devShortCleanNm': 'ООО "Регион Девелопмент"',
                    'devInn': '7712345678',
                    'devKpp': '771201001',
                    'devOgrn': '1234567890123',
                    'devLegalAddr': 'Москва, ул. Первая, 1',
                    'developerGroup': {'name': 'ГК Регион'},
                },
            ),
            DeveloperRegistrySourceItem(
                region_code='78',
                payload={
                    'devShortCleanNm': 'ООО "Регион Девелопмент"',
                    'devInn': '7712345678',
                    'devFactAddr': 'Санкт-Петербург, ул. Вторая, 2',
                    'developerGroup': {'name': 'ГК Регион'},
                },
            ),
        ]
    )

    summary = import_dom_rf_developers(client=client)

    developer = Developer.objects.get(name='ООО "Регион Девелопмент"')
    assert summary.source_records == 2
    assert summary.normalized_records == 1
    assert summary.created_developers == 1
    assert summary.created_company_groups == 1
    assert summary.created_developer_region_links == 2
    assert developer.company_group.name == 'ГК Регион'
    assert developer.legal_address == 'Москва, ул. Первая, 1'
    assert developer.actual_address == 'Санкт-Петербург, ул. Вторая, 2'
    assert developer.taxpayer_identification_number == '7712345678'
    assert set(developer.regions.values_list('code', flat=True)) == {
        '77',
        '78',
    }


@pytest.mark.django_db
def test_import_dom_rf_developers_updates_existing_without_blank_overwrite():
    """Importer should update by INN without blanking local values."""
    company_group = CompanyGroup.objects.create(name='Старая ГК')
    developer = Developer.objects.create(
        name='Старое название',
        company_group=company_group,
        legal_address='Старый юридический адрес',
        actual_address='Старый фактический адрес',
        taxpayer_identification_number='7712345678',
        description='Локальная заметка',
        is_active=False,
    )
    client = FakeDeveloperRegistryClient(
        [
            DeveloperRegistrySourceItem(
                region_code='77',
                payload={
                    'devShortCleanNm': 'Новое название',
                    'devInn': '7712345678',
                    'devFactAddr': '',
                    'devOgrn': '1234567890123',
                    'developerGroup': {'name': 'Новая ГК'},
                },
            ),
        ]
    )

    summary = import_dom_rf_developers(client=client)
    developer.refresh_from_db()

    assert summary.updated_developers == 1
    assert developer.name == 'Новое название'
    assert developer.company_group.name == 'Новая ГК'
    assert developer.legal_address == 'Старый юридический адрес'
    assert developer.actual_address == 'Старый фактический адрес'
    assert developer.description == 'Локальная заметка'
    assert developer.is_active is False
    assert developer.primary_state_registration_number == '1234567890123'

    second_summary = import_dom_rf_developers(client=client)
    assert second_summary.created_developers == 0
    assert second_summary.unchanged_developers == 1


@pytest.mark.django_db
def test_import_dom_rf_developers_reads_local_csv_source_file(tmp_path):
    """Importer should load developers from a local CSV source file."""
    source_file = tmp_path / 'developers.csv'
    source_file.write_text(
        (
            'Застройщик;Группа компаний;ИНН;КПП;ОГРН;'
            'Юридический адрес;Фактический адрес\n'
            'ООО Файл Девелопмент;ГК Файл;7712345678;'
            '771201001;1234567890123;Москва, ул. Первая, 1;'
            'Санкт-Петербург, ул. Вторая, 2\n'
        ),
        encoding='utf-8-sig',
    )

    client = FileDeveloperRegistryClient(source_file)
    summary = import_dom_rf_developers(client=client)

    developer = Developer.objects.get(name='ООО Файл Девелопмент')
    assert summary.source_records == 1
    assert summary.created_developers == 1
    assert summary.created_company_groups == 1
    assert developer.company_group.name == 'ГК Файл'
    assert developer.legal_address == 'Москва, ул. Первая, 1'
    assert developer.actual_address == 'Санкт-Петербург, ул. Вторая, 2'
    assert developer.taxpayer_identification_number == '7712345678'
    assert developer.tax_registration_reason_code == '771201001'
    assert developer.primary_state_registration_number == '1234567890123'

    second_summary = import_dom_rf_developers(client=client)
    assert second_summary.created_developers == 0
    assert second_summary.unchanged_developers == 1


def test_file_developer_registry_client_reads_json_source_file(tmp_path):
    """File client should read JSON files with common list wrappers."""
    source_file = tmp_path / 'developers.json'
    source_file.write_text(
        json.dumps(
            {
                'data': {
                    'items': [
                        {
                            'Наименование застройщика': 'ООО JSON Девелопмент',
                            'ГК': 'ГК JSON',
                            'ИНН': '7800000001',
                        }
                    ]
                }
            },
            ensure_ascii=False,
        ),
        encoding='utf-8',
    )

    items = list(FileDeveloperRegistryClient(source_file).fetch_developers())

    assert len(items) == 1
    assert items[0].payload['name'] == 'ООО JSON Девелопмент'
    assert items[0].payload['companyGroupName'] == 'ГК JSON'
    assert items[0].payload['inn'] == '7800000001'


def test_file_developer_registry_client_reads_xlsx_source_file(tmp_path):
    """File client should read XLSX files from every worksheet."""
    source_file = tmp_path / 'developers.xlsx'
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = '77'
    worksheet.append(
        ['Застройщик', 'Группа компаний', 'Адрес', 'ИНН', 'ОГРН', 'Регион']
    )
    worksheet.append(
        [
            'ООО XLSX Девелопмент',
            'NULL',
            'Москва, ул. Первая, 1',
            '7812345678',
            '1234567890123',
            77,
        ]
    )
    second_worksheet = workbook.create_sheet('78')
    second_worksheet.append(
        ['Застройщик', 'Группа компаний', 'Адрес', 'ИНН', 'ОГРН', 'Регион']
    )
    second_worksheet.append(
        [
            'ООО Второй Лист',
            'ГК XLSX',
            'Санкт-Петербург, ул. Вторая, 2',
            '7800000001',
            '1234567890124',
            78,
        ]
    )
    workbook.save(source_file)
    workbook.close()

    items = list(FileDeveloperRegistryClient(source_file).fetch_developers())

    assert len(items) == 2
    assert items[0].payload['name'] == 'ООО XLSX Девелопмент'
    assert items[0].payload['companyGroupName'] == ''
    assert items[0].payload['legalAddress'] == 'Москва, ул. Первая, 1'
    assert items[0].payload['inn'] == '7812345678'
    assert items[0].payload['ogrn'] == '1234567890123'
    assert items[0].payload['region'] == 77
    assert items[0].payload['_sourceSheetName'] == '77'
    assert items[1].payload['name'] == 'ООО Второй Лист'
    assert items[1].payload['companyGroupName'] == 'ГК XLSX'
    assert items[1].payload['region'] == 78


@pytest.mark.django_db
def test_import_dom_rf_developers_command_accepts_source_file(tmp_path):
    """Management command should support dry-run imports from local files."""
    source_file = tmp_path / 'developers.csv'
    source_file.write_text(
        'Застройщик,ИНН\nООО Командный Девелопмент,7722000000\n',
        encoding='utf-8',
    )
    output = StringIO()

    call_command(
        'import_dom_rf_developers',
        '--source-file',
        str(source_file),
        '--dry-run',
        stdout=output,
    )

    assert 'Проверка импорта ЕРЗ завершен' in output.getvalue()
    assert not Developer.objects.filter(
        name='ООО Командный Девелопмент'
    ).exists()


class RealEstateComplexDeleteViewTests(TestCase):
    """Описание класса RealEstateComplexDeleteViewTests.

    Инкапсулирует данные и поведение, необходимые для работы компонента
    в данном модуле.
    """

    def setUp(self):
        """Log in as moderator for complex delete tests."""
        self.client.force_login(
            create_moderator(
                'complex-delete-moderator@example.com',
                '+79992000002',
            )
        )

    def _create_complex(self) -> RealEstateComplex:
        """Описание метода _create_complex.

        Выполняет прикладную операцию текущего модуля.

        Возвращает:
            Any: Тип результата определяется вызывающим кодом.
        """
        region = Region.objects.create(name='Region 1', code='R1')
        city = City.objects.create(name='City 1', region=region)
        district = District.objects.create(name='District 1', city=city)
        developer = Developer.objects.create(name='Developer 1')
        estate_type = RealEstateType.objects.create(name='Apartment')
        estate_class = RealEstateClass.objects.create(
            name='Comfort', weight=Decimal('1.00')
        )
        return RealEstateComplex.objects.create(
            name='Complex 1',
            developer=developer,
            district=district,
            real_estate_class=estate_class,
            real_estate_type=estate_type,
        )


    def test_property_string_representation_contains_russian_labels(self):
        """Описание метода
        test_property_string_representation_contains_russian_labels.

        Проверяет ожидаемое поведение сценария в рамках автоматического
        теста.

        Возвращает:
            None: Тест завершится ошибкой при нарушении ожидаемого
            поведения.
        """
        complex_obj = self._create_complex()
        building = RealEstateComplexBuilding.objects.create(
            number='1',
            real_estate_complex=complex_obj,
        )
        layout = ApartmentLayout.objects.create(name='Layout 1')
        decoration = ApartmentDecoration.objects.create(name='Decoration 1')
        property_obj = Property.objects.create(
            apartment_number='101',
            building=building,
            decoration=decoration,
            layout=layout,
            area=Decimal('42.00'),
            floor=10,
            property_cost=Decimal('1000000.00'),
        )

        self.assertEqual(
            str(property_obj),
            'ЖК "Complex 1", корпус 1, кв. 101',
        )
class PropertyFormCascadeTests(TestCase):
    """Tests for property form dependent location selectors."""

    def setUp(self):
        """Create related location, complex, and building records."""
        self.client.force_login(
            create_moderator(
                'property-moderator@example.com',
                '+79992000003',
            )
        )
        self.region = Region.objects.create(name='Region 1', code='R1')
        self.other_region = Region.objects.create(name='Region 2', code='R2')
        self.city = City.objects.create(name='City 1', region=self.region)
        self.other_city = City.objects.create(
            name='City 2',
            region=self.other_region,
        )
        self.district = District.objects.create(
            name='District 1',
            city=self.city,
        )
        self.other_district = District.objects.create(
            name='District 2',
            city=self.other_city,
        )
        self.developer = Developer.objects.create(name='Developer 1')
        self.other_developer = Developer.objects.create(name='Developer 2')
        self.estate_type = RealEstateType.objects.create(name='Apartment')
        self.estate_class = RealEstateClass.objects.create(
            name='Comfort',
            weight=Decimal('1.00'),
        )
        self.complex = self.create_complex(
            'Complex 1',
            self.developer,
            self.district,
        )
        self.other_complex = self.create_complex(
            'Complex 2',
            self.other_developer,
            self.other_district,
        )
        self.building = RealEstateComplexBuilding.objects.create(
            number='1',
            real_estate_complex=self.complex,
        )
        self.other_building = RealEstateComplexBuilding.objects.create(
            number='2',
            real_estate_complex=self.other_complex,
        )
        self.layout = ApartmentLayout.objects.create(name='Layout 1')
        self.decoration = ApartmentDecoration.objects.create(
            name='Decoration 1'
        )
        self.window_view = WindowView.objects.create(name='Park')
        self.other_window_view = WindowView.objects.create(name='River')

    def create_complex(self, name, developer, district):
        """Create a complex with shared dictionary values."""
        return RealEstateComplex.objects.create(
            name=name,
            developer=developer,
            district=district,
            real_estate_class=self.estate_class,
            real_estate_type=self.estate_type,
        )


    def test_complexes_api_filters_by_developer_and_location(self):
        """The complexes API should support developer and location filters."""
        response = self.client.get(
            '/api/complexes/',
            {
                'developer_id': self.developer.pk,
                'region_id': self.region.pk,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item['id'] for item in response.json()],
            [self.complex.pk],
        )
        self.assertEqual(
            set(response.json()[0]),
            {
                'id',
                'name',
                'developer_id',
                'district_id',
                'district__city_id',
                'district__city__region_id',
            },
        )

    def test_complexes_api_rejects_invalid_id_filter(self):
        """The complexes API should reject invalid integer filters."""
        response = self.client.get(
            '/api/complexes/',
            {'region_id': 'not-a-number'},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json(), {'error': 'Invalid region_id.'})

    def test_complexes_api_returns_empty_list_without_filters(self):
        """The complexes API should not expose a full unfiltered dump."""
        response = self.client.get('/api/complexes/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    @override_settings(PUBLIC_CATALOG_API_MAX_RESULTS=1)
    def test_cities_api_limits_rows_and_fields(self):
        """The cities API should expose a bounded allowlisted payload."""
        City.objects.create(name='City 0', region=self.region)

        response = self.client.get(
            '/api/cities/',
            {'region_id': self.region.pk},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)
        self.assertEqual(set(response.json()[0]), {'id', 'name'})

    def test_buildings_api_requires_complex(self):
        """The buildings API should return rows only for a selected complex."""
        empty_response = self.client.get('/api/buildings/')
        selected_response = self.client.get(
            '/api/buildings/',
            {'complex_id': self.complex.pk},
        )

        self.assertEqual(empty_response.status_code, 200)
        self.assertEqual(empty_response.json(), [])
        self.assertEqual(
            [item['id'] for item in selected_response.json()],
            [self.building.pk],
        )
        self.assertEqual(
            set(selected_response.json()[0]),
            {'id', 'number', 'real_estate_complex_id'},
        )
