"""Protect native calculator geography and unchanged financial relationships."""

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext

from api_v1.test_location_filters import (  # noqa: F401
    complex_catalog, filtered_catalog, import_user, locality_catalog,
)
from bank.models import MortgageProgram, MortgageProgramRegionalCreditLimit
from location.models import LegacyLocationMapping, Region
from property.location_context import set_primary_location
from property.models import Property


@pytest.mark.django_db
def test_calculator_selectors_preserve_financial_region_and_bound_results(client, filtered_catalog):
    """Bound selector results and resolve the mapped financial region."""
    locality, _, building, apartment = filtered_catalog['strelna']
    legacy_region = Region.objects.create(pk=900001, name='Финансовый регион', code='LIM')
    LegacyLocationMapping.objects.filter(
        location_id=locality.region_id, model_name='region',
    ).update(legacy_id=legacy_region.pk)
    program = MortgageProgram.objects.create(name='Лимит', is_preferential=True, credit_limit=6000000)
    limit = MortgageProgramRegionalCreditLimit.objects.create(
        mortgage_program=program, region=legacy_region, credit_limit=12000000,
    )
    for index in range(26):
        Property.objects.create(
            building=building, apartment_number=f'ZZ-{index:02}', area=50, floor=2,
            layout=apartment.layout, decoration=apartment.decoration, property_cost=5000000,
        )
    context = client.get('/mortgage/financial-region/', {'regionLocationId': locality.region_id}).json()
    assert context['financialRegionId'] == legacy_region.pk
    with CaptureQueriesContext(connection) as queries:
        options = client.get('/mortgage/property-options/', {'buildingId': building.pk}).json()
    assert len(options['properties']) == 20 and options['nextPage'] == 2
    assert len(queries) <= 12
    matched = client.get('/mortgage/property-options/', {'buildingId': building.pk, 'q': 'ZZ-25'}).json()
    assert matched['properties'][0]['apartment_number'] == 'ZZ-25'
    assert matched['properties'][0]['financial_region_id'] == legacy_region.pk
    limit.refresh_from_db()
    assert limit.credit_limit == 12000000
    assert client.get('/mortgage/property-options/').json()['properties'] == []
    assert client.get('/mortgage/property-options/', {
        'buildingId': building.pk, 'localityId': filtered_catalog['pushkin'][0].pk,
    }).json()['properties'] == []


@pytest.mark.django_db
def test_property_selector_respects_building_override(client, filtered_catalog):
    """An explicit building binding wins over a moved project's primary territory."""
    locality, project, building, apartment = filtered_catalog['pushkin']
    previous = project.location_links.get(is_primary=True)
    set_primary_location(project, filtered_catalog['strelna'][0])
    building.complex_location = previous
    building.save(update_fields=['complex_location'])
    payload = client.get(f'/mortgage/property-cost/{apartment.pk}/').json()
    assert payload['locality_id'] == locality.pk


@pytest.mark.django_db
def test_financial_region_never_uses_numeric_coincidence(client, filtered_catalog):
    """Missing canonical mappings must not select a legacy region with the same PK."""
    locality = filtered_catalog['pushkin'][0]
    LegacyLocationMapping.objects.filter(location_id=locality.region_id, model_name='region').delete()
    assert client.get('/mortgage/financial-region/', {
        'regionLocationId': locality.region_id,
    }).json()['financialRegionId'] is None


@pytest.mark.django_db
@pytest.mark.parametrize('path', ['/mortgage/property-options/', '/mortgage/financial-region/'])
@pytest.mark.parametrize('value', ['invalid', '-1', '99999999999999999999999'])
def test_native_selectors_validate_identifiers(client, path, value):
    """Malformed public selector inputs produce validation errors, not SQL errors."""
    assert client.get(path, {'localityId': value}).status_code == 400
    assert client.post(path).status_code == 405
