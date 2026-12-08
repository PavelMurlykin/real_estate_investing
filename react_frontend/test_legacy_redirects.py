from urllib.parse import parse_qs, urlsplit

import pytest
from django.http import QueryDict
from django.urls import resolve, reverse

from .bookmarks import LEGACY_VIEW_TO_REACT_ROUTE, build_react_frontend_url


LEGACY_PAGE_REDIRECT_CASES = (
    ('/', '/'),
    ('/users/register/', '/users/register/'),
    ('/users/login/', '/users/login/'),
    ('/users/profile/edit/', '/users/profile/edit/'),
    ('/users/password/change/', '/users/password/change/'),
    ('/users/password/change/done/', '/users/profile/edit/'),
    ('/users/password/reset/', '/users/password/reset/'),
    ('/users/password/reset/done/', '/users/password/reset/'),
    ('/users/password/reset/user-token/reset-token/', '/users/password/reset/user-token/reset-token/'),
    ('/users/password/reset/complete/', '/users/login/'),
    ('/property/dictionaries/', '/property/dictionaries/'),
    ('/property/company-groups/', '/property/company-groups/'),
    ('/property/company-groups/create/', '/property/company-groups/create/'),
    ('/property/company-groups/11/update/', '/property/company-groups/11/update/'),
    ('/property/company-groups/11/delete/', '/property/company-groups/'),
    ('/property/developers/', '/property/developers/'),
    ('/property/developers/create/', '/property/developers/create/'),
    ('/property/developers/import-registry/', '/property/developers/'),
    ('/property/developers/11/update/', '/property/developers/11/update/'),
    ('/property/developers/11/delete/', '/property/developers/'),
    ('/property/complexes/', '/property/complexes/'),
    ('/property/complexes/create/', '/property/complexes/create/'),
    ('/property/complexes/11/update/', '/property/complexes/11/update/'),
    ('/property/complexes/11/', '/property/complexes/11/'),
    ('/property/complexes/11/delete/', '/property/complexes/11/'),
    ('/property/', '/property/'),
    ('/property/create/', '/property/create/'),
    ('/property/11/', '/property/11/'),
    ('/property/11/update/', '/property/11/update/'),
    ('/property/11/delete/', '/property/11/'),
    ('/locations/', '/locations/'),
    ('/bank/', '/bank/'),
    ('/bank/banks/create/', '/bank/banks/create/'),
    ('/bank/banks/11/', '/bank/banks/11/'),
    ('/bank/banks/11/edit/', '/bank/banks/11/edit/'),
    ('/bank/developer-programs/', '/bank/developer-programs/'),
    ('/bank/developer-programs/create/', '/bank/developer-programs/create/'),
    ('/bank/developer-programs/import/', '/bank/developer-programs/'),
    ('/bank/developer-programs/11/edit/', '/bank/developer-programs/11/edit/'),
    ('/bank/developer-programs/11/delete/', '/bank/developer-programs/11/'),
    ('/bank/key-rate/', '/bank/key-rate/'),
    ('/mortgage/', '/mortgage/'),
    ('/mortgage/calculations/', '/mortgage/calculations/'),
    ('/mortgage/calculations/11/', '/mortgage/calculations/11/'),
    ('/mortgage/trench-calculations/', '/mortgage/trench-calculations/'),
    ('/mortgage/trench-calculations/11/', '/mortgage/trench-calculations/11/'),
    ('/customers/', '/customers/'),
    ('/customers/create/', '/customers/create/'),
    ('/customers/11/', '/customers/11/'),
    ('/customers/11/update/', '/customers/11/update/'),
    ('/customers/11/delete/', '/customers/11/'),
    ('/mortgage/calculations/11/delete/', '/mortgage/calculations/11/'),
    ('/mortgage/trench-calculations/11/delete/', '/mortgage/trench-calculations/11/'),
)


@pytest.mark.parametrize(
    ('legacy_path', 'expected_location'),
    LEGACY_PAGE_REDIRECT_CASES,
)
def test_cutover_serves_every_migrated_legacy_page(
    client,
    legacy_path,
    expected_location,
):
    """Every declared legacy page should resolve to its React destination."""
    response = client.get(legacy_path)

    if legacy_path == expected_location:
        assert response.status_code == 200
        assert b'id="root"' in response.content
    else:
        assert response.status_code == 302
        assert response['Location'] == expected_location


def test_redirect_cases_cover_the_complete_manifest():
    """The redirect manifest must have an independent case for every route."""
    tested_view_names = {
        resolve(legacy_path).view_name
        for legacy_path, _ in LEGACY_PAGE_REDIRECT_CASES
    }

    assert tested_view_names == set(LEGACY_VIEW_TO_REACT_ROUTE)


def test_cutover_preserves_query_parameters(client):
    """Search, filter and repeated query values should survive redirects."""
    response = client.get(
        '/app/properties/',
        {'search': 'Москва центр', 'page': 2, 'region': ['1', '2']},
    )
    destination = urlsplit(response['Location'])

    assert response.status_code == 302
    assert destination.path == '/property/'
    assert parse_qs(destination.query) == {
        'search': ['Москва центр'],
        'page': ['2'],
        'region': ['1', '2'],
    }


@pytest.mark.parametrize(
    ('legacy_path', 'expected_location'),
    (
        (
            '/property/dictionaries/?model=window_view&edit=7&page=2',
            '/property/dictionaries/window-views/7/edit/?page=2',
        ),
        (
            '/locations/?model=city&edit=8&page=3',
            '/locations/cities/8/edit/?page=3',
        ),
        (
            '/locations/?model=metro_line&edit=9',
            '/locations/metro-lines/9/edit/',
        ),
        (
            '/bank/?model=mortgage_program&edit=10',
            '/bank/mortgage-programs/10/edit/',
        ),
        (
            '/bank/?model=mortgage_program_alias&edit=11&page=4',
            '/bank/mortgage-programs/?page=4',
        ),
    ),
)
def test_cutover_translates_catalog_tabs_and_inline_editing(
    client,
    legacy_path,
    expected_location,
):
    """Combined legacy catalogs should open the equivalent React section."""
    response = client.get(legacy_path)

    assert response.status_code == 302
    assert response['Location'] == expected_location


@pytest.mark.parametrize('method', ('POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS'))
@pytest.mark.parametrize('path', ('/', '/property/create/', '/app/properties/'))
def test_page_routes_only_accept_safe_methods(client, method, path):
    """Reject writes to both the SPA shell and old bookmark URLs."""
    response = client.generic(method, path)
    assert response.status_code == 405
    assert 'Location' not in response


def test_cutover_supports_head_requests(client):
    """HEAD should return shell headers without a response body."""
    response = client.head('/')
    assert response.status_code == 200
    assert response.content == b''


@pytest.mark.parametrize('view_name, arguments', (
    ('api_v1:session', {}),
    ('health_check', {}),
    ('customer:calculations_export_word', {'pk': 11}),
    ('mortgage:property_cost_api', {'pk': 11}),
    ('mortgage:developer_mortgage_programs_api', {}),
    ('bank:developer_mortgage_program_complex_options', {}),
))
def test_backend_routes_remain_outside_the_react_shell(view_name, arguments):
    """The API, health check, and downloads retain dedicated handlers."""
    assert resolve(reverse(view_name, kwargs=arguments)).view_name == view_name
    assert build_react_frontend_url(view_name, arguments) is None


def test_old_login_bookmark_preserves_the_return_path(client):
    """Restore a prefixed destination, including its original filters."""
    response = client.get('/app/login/', {'next': '/app/properties/31/edit?customerId=4#details'})
    assert response.status_code == 302
    assert urlsplit(response.url).path == '/users/login/'
    assert parse_qs(urlsplit(response.url).query) == {
        'next': ['/property/31/update/?customerId=4#details'],
    }


def test_redirect_builder_encodes_dynamic_path_segments():
    """Path arguments and query values must not change the local origin."""
    destination = build_react_frontend_url(
        'users:password_reset_confirm',
        {'uidb64': '//external.example', 'token': 'token?next=bad'},
        QueryDict('next=https%3A%2F%2Fexternal.example'),
    )

    assert destination == (
        '/users/password/reset/%2F%2Fexternal.example/token%3Fnext%3Dbad/'
        '?next=https%3A%2F%2Fexternal.example'
    )


def test_redirect_builder_fails_closed_for_missing_arguments():
    """An incomplete route must fall through rather than crash a request."""
    assert build_react_frontend_url('property:detail', {}) is None
    assert build_react_frontend_url('unknown:view', {}) is None


@pytest.mark.parametrize(
    ('legacy_path', 'expected_parameters'),
    (
        ('/mortgage/?property_id=3&customer=12',
         {'propertyId': ['3'], 'customerId': ['12']}),
        ('/mortgage/?property_id=3&propertyId=4&sample=7',
         {'propertyId': ['4'], 'sample': ['7']}),
        ('/property/?filter_city=2&filter_complex=3&filter_area=52.4'
         '&sort_by=property_cost&sort_dir=desc&customer=12',
         {'city': ['2'], 'realEstateComplex': ['3'], 'area': ['52.4'],
          'ordering': ['-propertyCost'], 'customerId': ['12']}),
        ('/property/?filter_area_from=40&filter_area_to=55.5'
         '&filter_property_cost_from=1000000&filter_property_cost_to=6000000',
         {'areaFrom': ['40'], 'areaTo': ['55.5'],
          'propertyCostFrom': ['1000000'], 'propertyCostTo': ['6000000']}),
        ('/mortgage/calculations/?city=2&cost_from=100&term_to=30'
         '&sort=monthly_payment&order=desc',
         {'city': ['2'], 'costFrom': ['100'], 'termTo': ['30'],
          'ordering': ['-mainMonthlyPayment']}),
        ('/customers/12/?q=центр&initial_payment_from=100&city=2'
         '&sort=cost&order=asc',
         {'calculationQ': ['центр'], 'calculationInitialPaymentFrom': ['100'],
          'calculationCity': ['2'], 'calculationOrdering': ['finalPropertyCost']}),
        ('/property/complexes/?filter_name=Центр&filter_city=2'
         '&sort_by=buildings_count&sort_dir=desc',
         {'search': ['Центр'], 'cityId': ['2'], 'ordering': ['-buildingCount']}),
    ),
)
def test_cutover_preserves_business_meaning(client, legacy_path,
                                          expected_parameters):
    """Translate old links without losing object, customer or filter context."""
    response = client.get(legacy_path)
    assert response.status_code == 302
    assert parse_qs(urlsplit(response['Location']).query) == expected_parameters


def test_legacy_query_flag_no_longer_selects_a_django_page(client):
    """Old links with the fallback flag still open a React page."""
    response = client.get('/mortgage/?legacy=1', follow=True)
    assert response.redirect_chain == [('/mortgage/', 302)]
    assert b'id="root"' in response.content
