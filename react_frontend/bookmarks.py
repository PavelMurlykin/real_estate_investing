from urllib.parse import quote

from django.http import QueryDict


LEGACY_VIEW_TO_REACT_ROUTE = {
    'homepage:index': '',
    'users:register': 'users/register/',
    'users:login': 'users/login/',
    'users:profile_edit': 'users/profile/edit/',
    'users:password_change': 'users/password/change/',
    'users:password_change_done': 'users/profile/edit/',
    'users:password_reset': 'users/password/reset/',
    'users:password_reset_done': 'users/password/reset/',
    'users:password_reset_confirm': 'users/password/reset/{uidb64}/{token}/',
    'users:password_reset_complete': 'users/login/',
    'property:dictionary_catalog': 'property/dictionaries/',
    'property:company_group_list': 'property/company-groups/',
    'property:company_group_create': 'property/company-groups/create/',
    'property:company_group_update': 'property/company-groups/{pk}/update/',
    'property:company_group_delete': 'property/company-groups/',
    'property:developer_list': 'property/developers/',
    'property:developer_create': 'property/developers/create/',
    'property:developer_registry_import': 'property/developers/',
    'property:developer_update': 'property/developers/{pk}/update/',
    'property:developer_delete': 'property/developers/',
    'property:complex_list': 'property/complexes/',
    'property:complex_create': 'property/complexes/create/',
    'property:complex_update': 'property/complexes/{pk}/update/',
    'property:complex_detail': 'property/complexes/{pk}/',
    'property:complex_delete': 'property/complexes/{pk}/',
    'property:list': 'property/',
    'property:create': 'property/create/',
    'property:detail': 'property/{pk}/',
    'property:update': 'property/{pk}/update/',
    'property:delete': 'property/{pk}/',
    'location:location_catalog': 'locations/',
    'bank:catalog': 'bank/',
    'bank:bank_create': 'bank/banks/create/',
    'bank:bank_detail': 'bank/banks/{pk}/',
    'bank:bank_update': 'bank/banks/{pk}/edit/',
    'bank:developer_mortgage_program_list': 'bank/developer-programs/',
    'bank:developer_mortgage_program_create': 'bank/developer-programs/create/',
    'bank:developer_mortgage_program_import': 'bank/developer-programs/',
    'bank:developer_mortgage_program_update': 'bank/developer-programs/{pk}/edit/',
    'bank:developer_mortgage_program_delete': 'bank/developer-programs/{pk}/',
    'bank:key_rate_list': 'bank/key-rate/',
    'mortgage:mortgage_calculator': 'mortgage/',
    'mortgage:calculation_list': 'mortgage/calculations/',
    'mortgage:calculation_detail': 'mortgage/calculations/{pk}/',
    'mortgage:calculation_delete': 'mortgage/calculations/{pk}/',
    'mortgage:trench_calculation_list': 'mortgage/trench-calculations/',
    'mortgage:trench_calculation_detail': 'mortgage/trench-calculations/{pk}/',
    'mortgage:trench_calculation_delete': 'mortgage/trench-calculations/{pk}/',
    'customer:list': 'customers/',
    'customer:create': 'customers/create/',
    'customer:detail': 'customers/{pk}/',
    'customer:update': 'customers/{pk}/update/',
    'customer:delete': 'customers/{pk}/',
}

CATALOG_REACT_ROUTES = {
    'property:dictionary_catalog': {
        'real_estate_type': 'property/dictionaries/real-estate-types/',
        'real_estate_class': 'property/dictionaries/real-estate-classes/',
        'apartment_layout': 'property/dictionaries/apartment-layouts/',
        'apartment_decoration': 'property/dictionaries/apartment-decorations/',
        'window_view': 'property/dictionaries/window-views/',
        'transport_accessibility_type': (
            'property/dictionaries/transport-accessibility-types/'
        ),
    },
    'location:location_catalog': {
        'region': 'locations/regions/',
        'city': 'locations/cities/',
        'locality': 'locations/localities/',
        'district': 'locations/districts/',
        'metro': 'locations/metro/',
        'metro_line': 'locations/metro-lines/',
        'metro_system': 'locations/metro-systems/',
    },
    'bank:catalog': {
        'bank': 'bank/banks/',
        'mortgage_program': 'bank/mortgage-programs/',
        'mortgage_program_regional_credit_limit': 'bank/mortgage-programs/',
        'mortgage_program_alias': 'bank/mortgage-programs/',
        'bank_program': 'bank/',
    },
}

EDITABLE_CATALOG_MODELS = {
    'property:dictionary_catalog': frozenset(
        CATALOG_REACT_ROUTES['property:dictionary_catalog'],
    ),
    'location:location_catalog': frozenset(
        {
            'region',
            'city',
            'locality',
            'district',
            'metro',
            'metro_line',
            'metro_system',
        },
    ),
    'bank:catalog': frozenset({'bank', 'mortgage_program'}),
}


def translate_legacy_query_parameters(view_name, parameters):
    """Translate legacy business context and table state to React names."""
    aliases = {'customer': 'customerId'}
    ordering_fields = {}
    ordering_parameter = 'ordering'
    if view_name == 'mortgage:mortgage_calculator':
        aliases['property_id'] = 'propertyId'
    elif view_name == 'property:list':
        aliases.update({
            'filter_city': 'city', 'filter_developer': 'developer',
            'filter_complex': 'realEstateComplex',
            'filter_building': 'building',
            'filter_apartment_number': 'apartmentNumber',
            'filter_layout': 'layout', 'filter_area': 'area',
            'filter_property_cost': 'propertyCost',
            'filter_area_from': 'areaFrom', 'filter_area_to': 'areaTo',
            'filter_property_cost_from': 'propertyCostFrom',
            'filter_property_cost_to': 'propertyCostTo',
        })
        ordering_fields = {
            'city': 'city', 'developer': 'developer',
            'complex': 'realEstateComplex', 'building': 'building',
            'apartment_number': 'apartmentNumber', 'layout': 'layout',
            'area': 'area', 'property_cost': 'propertyCost',
        }
    elif view_name in {
        'mortgage:calculation_list', 'mortgage:trench_calculation_list',
        'customer:detail',
    }:
        for prefix in ('cost', 'initial_payment', 'monthly_payment',
                       'term', 'rate'):
            new_prefix = {
                'initial_payment': 'initialPayment',
                'monthly_payment': 'monthlyPayment',
            }.get(prefix, prefix)
            for boundary in ('from', 'to'):
                aliases[f'{prefix}_{boundary}'] = (
                    f'{new_prefix}{boundary.capitalize()}'
                )
        ordering_fields = {
            'city': 'city', 'timestamp': 'createdAt',
            'object': 'realEstateComplex', 'cost': 'finalPropertyCost',
            'initial_payment': 'initialPaymentRubles',
            'monthly_payment': (
                'mainMonthlyPayment'
                if view_name == 'mortgage:calculation_list'
                else 'monthlyPayment'
            ),
            'term': 'mortgageTermMonths', 'rate': 'annualRate',
        }
        if view_name == 'customer:detail':
            aliases.update({'city': 'city', 'q': 'q', **{
                name: name for name in ('regionLocationId', 'districtLocationId', 'localityId', 'locationId')
            }})
            aliases = {
                old: f'calculation{new[0].upper()}{new[1:]}'
                for old, new in aliases.items()
                if old != 'customer'
            }
            ordering_parameter = 'calculationOrdering'
    else:
        aliases['filter_name'] = 'q'
        ordering_fields = {'name': 'name'}
        if view_name == 'property:developer_list':
            aliases.update({
                'filter_company_group': 'companyGroupId',
                'filter_region': 'regionId',
            })
            ordering_fields['company_group'] = 'companyGroup'
        elif view_name == 'property:complex_list':
            aliases.update({
                'filter_name': 'search', 'filter_developer': 'developerId',
                'filter_city': 'cityId',
                'filter_real_estate_class': 'realEstateClassId',
                'filter_real_estate_type': 'realEstateTypeId',
                'filter_buildings_count': 'buildingCount',
            })
            ordering_fields.update({
                'developer': 'developer', 'city': 'city',
                'real_estate_class': 'realEstateClass',
                'real_estate_type': 'realEstateType',
                'buildings_count': 'buildingCount',
            })
        elif view_name == 'location:location_catalog':
            aliases.update({
                'filter_city': 'cityId', 'filter_metro_line': 'metroLineId',
                'filter_system': 'systemId',
            })
            ordering_fields.update({
                'station': 'name', 'metro_line': 'metroLine',
                'metro_line__city': 'city',
            })
        elif view_name == 'bank:catalog':
            aliases['filter_bank_scope'] = 'scope'
    for old_name, new_name in aliases.items():
        if old_name not in parameters or old_name == new_name:
            continue
        if new_name not in parameters:
            parameters.setlist(new_name, parameters.getlist(old_name))
        parameters.pop(old_name)
    if parameters.get('scope') == 'with_programs':
        parameters['scope'] = 'withPrograms'
    sort_field = parameters.get('sort_by') or parameters.get('sort')
    if sort_field in ordering_fields:
        direction = parameters.get('sort_dir') or parameters.get('order')
        prefix = '-' if direction == 'desc' else ''
        parameters.setdefault(
            ordering_parameter, f'{prefix}{ordering_fields[sort_field]}'
        )
        for name in ('sort_by', 'sort_dir', 'sort', 'order'):
            parameters.pop(name, None)


def specialize_catalog_route(
    view_name: str,
    default_route: str,
    query_parameters: QueryDict,
) -> str:
    """Translate a legacy catalog tab and inline edit into a React route."""
    routes_by_model = CATALOG_REACT_ROUTES.get(view_name)
    if routes_by_model is None:
        return default_route

    requested_model = query_parameters.get('model', '')
    route = routes_by_model.get(requested_model, default_route)
    if view_name == 'location:location_catalog' and requested_model in {
        'region', 'city', 'locality', 'district',
    }:
        canonical_identifier = query_parameters.get('locationId', '')
        if canonical_identifier.isdecimal():
            query_parameters['editLocationId'] = canonical_identifier
            query_parameters.pop('locationId', None)
    edit_identifier = query_parameters.get('edit', '')
    query_parameters.pop('model', None)
    query_parameters.pop('edit', None)

    if (
        requested_model in EDITABLE_CATALOG_MODELS[view_name]
        and edit_identifier.isdecimal()
    ):
        safe_identifier = quote(edit_identifier, safe='')
        return f'{route}{safe_identifier}/edit/'
    if requested_model in {'bank', 'region', 'real_estate_type'}:
        return default_route
    return route


def build_react_frontend_url(
    view_name: str,
    route_keyword_arguments: dict[str, object],
    query_parameters: QueryDict | None = None,
) -> str | None:
    """Build a local React URL for a migrated legacy Django page."""
    route_pattern = LEGACY_VIEW_TO_REACT_ROUTE.get(view_name)
    if route_pattern is None:
        return None

    remaining_query_parameters = (
        query_parameters.copy()
        if query_parameters is not None
        else QueryDict(mutable=True)
    )
    remaining_query_parameters.pop('legacy', None)
    route_pattern = specialize_catalog_route(
        view_name,
        route_pattern,
        remaining_query_parameters,
    )
    translate_legacy_query_parameters(view_name, remaining_query_parameters)

    safe_route_arguments = {
        name: quote(str(value), safe='')
        for name, value in route_keyword_arguments.items()
    }
    try:
        route = route_pattern.format_map(safe_route_arguments)
    except KeyError:
        return None

    destination = f'/{route}'
    if remaining_query_parameters:
        query_string = remaining_query_parameters.urlencode()
        if query_string:
            destination = f'{destination}?{query_string}'
    return destination
