import pytest
from django.test import Client
from django.urls import reverse


@pytest.mark.django_db
@pytest.mark.parametrize(
    ('shell_path', 'calculation_path'),
    [
        ('/mortgage/', '/api/v1/mortgage/calculate/'),
        ('/mortgage/trench/', '/api/v1/mortgage/trench/calculate/'),
    ],
)
def test_shell_initializes_csrf_before_the_session_request(
    settings, shell_path, calculation_path,
):
    """Allow the first API request while retaining mandatory CSRF headers."""
    protected_client = Client(enforce_csrf_checks=True)
    response = protected_client.get(shell_path)
    assert response.status_code == 200
    cookie_name = settings.CSRF_COOKIE_NAME
    assert cookie_name in response.cookies
    token = protected_client.cookies[cookie_name].value
    rejected = protected_client.post(
        calculation_path, {}, content_type='application/json',
    )
    assert rejected.status_code == 403
    validated = protected_client.post(
        calculation_path, {}, content_type='application/json',
        HTTP_X_CSRFTOKEN=token,
    )
    assert validated.status_code == 400
    assert 'propertyCost' in validated.json()



@pytest.mark.django_db
@pytest.mark.parametrize('path', (
    '/', '/property/', '/property/42/update/', '/customers/42/',
    '/mortgage/trench/', '/mortgage/trench-calculations/42/',
    '/users/password/reset/confirm/', '/users/password/reset/person/token/',
))
def test_react_pages_serve_the_production_build_without_database_access(
    client, path, django_assert_num_queries,
):
    """Return Vite HTML on direct access and avoid caching its asset references."""
    with django_assert_num_queries(0):
        response = client.get(path)
    assert response.status_code == 200
    assert b'id="root"' in response.content
    assert b'/static/react/app-' in response.content
    assert b'.css' in response.content
    assert 'no-store' in response['Cache-Control']


def test_react_shell_loads_new_asset_urls_after_rebuild(client, settings, tmp_path):
    """Read the HTML from the current build on each request."""
    settings.BASE_DIR = tmp_path
    build_directory = tmp_path / 'static' / 'react'
    build_directory.mkdir(parents=True)
    index = build_directory / 'index.html'
    for asset in ('app-first.js', 'app-second.js'):
        index.write_text(f'<script src="/static/react/{asset}"></script>', encoding='utf-8')
        assert asset.encode() in client.get('/').content


def test_react_shell_reports_missing_build(client, settings, tmp_path):
    """Expose an unavailable shell clearly before a local Vite build."""
    settings.BASE_DIR = tmp_path
    response = client.get('/')
    assert response.status_code == 503
    assert b'npm run build' in response.content


def test_unknown_page_renders_react_but_unknown_api_does_not(client, settings):
    """Keep distinct 404 responses for browser pages and server endpoints."""
    settings.DEBUG = False
    page = client.get('/unknown-page/')
    assert page.status_code == 404
    assert b'id="root"' in page.content
    response = client.get('/api/v1/unknown-endpoint/')
    assert response.status_code == 404
    assert b'id="root"' not in response.content


def test_django_admin_uses_its_own_login_page(client):
    """Keep staff administration available after deleting application templates."""
    response = client.get(reverse('admin:login'))
    assert response.status_code == 200
    assert reverse('admin:login').encode() in response.content
    assert b'id="root"' not in response.content
