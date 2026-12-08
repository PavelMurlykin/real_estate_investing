from urllib.parse import urlsplit, urlunsplit

from django.conf import settings
from django.http import HttpResponse, HttpResponseRedirect
from django.urls import Resolver404, resolve, reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_safe
from django.views.defaults import page_not_found

from .bookmarks import build_react_frontend_url


@never_cache
@ensure_csrf_cookie
def serve_react_shell(request):
    """Serve Vite's HTML with the asset URLs from the current build."""
    try:
        index = (settings.BASE_DIR / 'static' / 'react' / 'index.html').read_bytes()
    except FileNotFoundError:
        return HttpResponse(
            'Интерфейс не собран. Выполните npm run build в каталоге frontend.',
            status=503,
            content_type='text/plain; charset=utf-8',
        )
    return HttpResponse(index, content_type='text/html; charset=utf-8')


@require_safe
def react_page(request, **route_arguments):
    """Serve a React page and translate supported query parameters from bookmarks."""
    view_name = request.resolver_match.view_name
    parameters = request.GET
    if view_name == 'users:login' and 'next' in parameters:
        updated_path = update_bookmark_path(parameters['next'])
        if updated_path != parameters['next']:
            parameters = parameters.copy()
            parameters['next'] = updated_path
    destination = build_react_frontend_url(view_name, route_arguments, parameters)
    if destination is not None and destination != request.get_full_path():
        return HttpResponseRedirect(destination)
    return serve_react_shell(request)


def update_bookmark_path(value):
    """Resolve a local React bookmark used as a login return URL."""
    if not value.startswith(('/app/', '/app?')) and value != '/app':
        return value
    parsed = urlsplit(value)
    try:
        match = resolve(parsed.path.rstrip('/') + '/')
    except Resolver404:
        return value
    if match.func is not redirect_bookmark:
        return value
    arguments = dict(match.kwargs)
    destination = arguments.pop('destination')
    path = reverse(destination, kwargs=arguments)
    return urlunsplit(('', '', path, parsed.query, parsed.fragment))


@require_safe
def redirect_bookmark(request, destination, **route_arguments):
    """Open an existing /app/ bookmark at its current address."""
    parameters = request.GET.copy()
    if destination == 'users:login' and 'next' in parameters:
        parameters['next'] = update_bookmark_path(parameters['next'])
    path = reverse(destination, kwargs=route_arguments)
    query = parameters.urlencode()
    return HttpResponseRedirect(f'{path}?{query}' if query else path)


def frontend_not_found(request, exception):
    """Render the client-side error page for an unknown public page URL."""
    if request.method in ('GET', 'HEAD') and request.path_info.split('/')[1] not in {
        'admin', 'api', 'health', 'media', 'static',
    } and request.resolver_match is None:
        response = serve_react_shell(request)
        if response.status_code == 200:
            response.status_code = 404
        return response
    return page_not_found(request, exception)
