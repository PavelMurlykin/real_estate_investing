"""Bounded public catalog lookups for the native calculator."""


from django import forms
from django.core.paginator import Paginator
from django.db.models import Case, IntegerField, Value, When
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET

from bank.models import DeveloperMortgageProgram
from location.models import Location
from property.location_context import building_geography_prefetch, geography_prefetch
from property.location_filters import apply_location_scopes
from property.models import Property, RealEstateComplexBuilding

from .location_fields import financial_region_identifier


class CalculatorSelectorQueryForm(forms.Form):
    """Bound externally supplied identifiers before using them in ORM scopes."""

    q = forms.CharField(required=False, max_length=50)

    def __init__(self, *args, **kwargs):
        """Use the same positive bigint bounds for all optional identifiers."""
        super().__init__(*args, **kwargs)
        for name in ['buildingId', 'regionLocationId', 'districtLocationId', 'localityId', 'page']:
            self.fields[name] = forms.IntegerField(
                required=False, min_value=1, max_value=9223372036854775807,
            )


def calculator_properties():
    """Load effective geography in a fixed number of queries per page."""
    return Property.objects.select_related(
        'building__real_estate_complex',
    ).prefetch_related(
        geography_prefetch('building__real_estate_complex__'),
        building_geography_prefetch('building__'),
    )


@require_GET
def property_options(request):
    """Search apartments within one building without exposing private records."""
    form = CalculatorSelectorQueryForm(request.GET)
    if not form.is_valid():
        return JsonResponse({'errors': form.errors}, status=400)
    parameters = form.cleaned_data
    building_id = parameters.get('buildingId')
    properties = calculator_properties().filter(building_id=building_id)
    properties = apply_location_scopes(properties, parameters, buildings=True)
    query = parameters.get('q', '')
    if query:
        properties = properties.filter(apartment_number__icontains=query)
    properties = properties.annotate(exact_number=Case(
        When(apartment_number__iexact=query, then=Value(0)),
        default=Value(1), output_field=IntegerField(),
    ))
    page = Paginator(properties.order_by('exact_number', 'apartment_number', 'pk'), 20).get_page(
        parameters.get('page') or 1,
    )
    return JsonResponse({
        'properties': [_get_property_payload(item) for item in page],
        'nextPage': page.next_page_number() if page.has_next() else None,
    })


@require_GET
def financial_region(request):
    """Return a Location for the calculator and preserve the previous JSON contract."""
    form = CalculatorSelectorQueryForm(request.GET)
    if not form.is_valid():
        return JsonResponse({'errors': form.errors}, status=400)
    region_id = form.cleaned_data.get('regionLocationId')
    canonical = request.GET.get('canonicalLocations') == 'true'
    if canonical and region_id and not Location.objects.filter(pk=region_id, location_type__category='region').exists():
        return JsonResponse({'errors': {'regionLocationId': ['Выберите регион.']}}, status=400)
    identifier = financial_region_identifier(region_id)
    if not region_id:
        building_id = form.cleaned_data.get('buildingId')
        building = RealEstateComplexBuilding.objects.select_related(
            'real_estate_complex',
        ).prefetch_related(
            geography_prefetch('real_estate_complex__'), building_geography_prefetch(),
        ).filter(pk=building_id).first() if building_id else None
        if building:
            geography = building.geography
            region_id = geography.region_location_id
            if canonical or not region_id:
                identifier = geography.region_id
    payload = {'financialRegionId': identifier}
    if canonical:
        payload['financialRegionLocationId'] = region_id
    return JsonResponse(payload)


def _get_property_payload(property_obj):
    """Return property data used by the calculator UI."""
    real_estate_complex = property_obj.building.real_estate_complex
    geography = property_obj.building.geography

    return {
        'id': property_obj.pk,
        'region_location_id': geography.region_location_id,
        'district_location_id': geography.district_location_id,
        'locality_id': geography.locality_id,
        'financial_region_id': geography.region_id,
        'property_cost': str(property_obj.property_cost),
        'city_id': property_obj.building.geography.city_id,
        'district_id': real_estate_complex.district_id,
        'developer_id': real_estate_complex.developer_id,
        'complex_id': real_estate_complex.pk,
        'building_id': property_obj.building_id,
        'apartment_number': property_obj.apartment_number,
        'area': str(property_obj.area),
        'layout_id': property_obj.layout_id,
        'floor': property_obj.floor,
        'decoration_id': property_obj.decoration_id,
    }


def _decimal_to_json_value(value):
    """Convert decimal values to frontend-friendly strings."""
    if value in (None, ''):
        return ''
    return str(value)


def _empty_developer_mortgage_program_payload():
    """Return the fallback payload that keeps all calculator banks visible."""
    return {
        'has_programs': False,
        'bank_ids': [],
        'programs': [],
    }


def _serialize_developer_mortgage_program(developer_program_values):
    """Return calculator fields for one developer mortgage program."""
    return {
        'id': developer_program_values['id'],
        'bank_id': developer_program_values['bank_id'],
        'bank_name': developer_program_values['bank__name'],
        'mortgage_program_id': developer_program_values[
            'mortgage_program_id'
        ],
        'mortgage_program_name': developer_program_values[
            'mortgage_program__name'
        ],
        'real_estate_complex_id': (
            developer_program_values['real_estate_complex_id'] or ''
        ),
        'real_estate_complex_name': (
            developer_program_values['real_estate_complex__name'] or ''
        ),
        'price_increase_percent': _decimal_to_json_value(
            developer_program_values['price_increase_percent']
        ),
        'minimum_initial_payment_percent': _decimal_to_json_value(
            developer_program_values['minimum_initial_payment_percent']
        ),
        'maximum_loan_term_years': (
            developer_program_values['maximum_loan_term_years'] or ''
        ),
        'interest_rate': _decimal_to_json_value(
            developer_program_values['interest_rate']
        ),
        'grace_period_months': (
            developer_program_values['grace_period_months'] or ''
        ),
        'grace_period_interest_rate': _decimal_to_json_value(
            developer_program_values['grace_period_interest_rate']
        ),
    }


@require_GET
def property_cost_api(request, pk):
    """Описание метода property_cost_api.

    Выполняет прикладную операцию текущего модуля.

    Аргументы:
        request: Входной параметр, влияющий на работу метода.
        pk: Входной параметр, влияющий на работу метода.

    Возвращает:
        Any: Тип результата определяется вызывающим кодом.
    """
    property_obj = get_object_or_404(
        calculator_properties(),
        pk=pk,
    )
    return JsonResponse(_get_property_payload(property_obj))


@require_GET
def developer_mortgage_programs_api(request):
    """Return active mortgage conditions for the selected developer group."""
    developer_id = request.GET.get('developer', '')
    if not developer_id.isdecimal():
        return JsonResponse(_empty_developer_mortgage_program_payload())

    developer_programs = list(
        DeveloperMortgageProgram.objects.filter(
            company_group__developers__pk=developer_id,
            is_active=True,
        )
        .order_by(
            'bank__name',
            'mortgage_program__name',
            'real_estate_complex_id',
            'pk',
        )
        .values(
            'id',
            'bank_id',
            'bank__name',
            'mortgage_program_id',
            'mortgage_program__name',
            'real_estate_complex_id',
            'real_estate_complex__name',
            'price_increase_percent',
            'minimum_initial_payment_percent',
            'maximum_loan_term_years',
            'interest_rate',
            'grace_period_months',
            'grace_period_interest_rate',
        )
    )
    if not developer_programs:
        return JsonResponse(_empty_developer_mortgage_program_payload())

    return JsonResponse(
        {
            'has_programs': True,
            'bank_ids': sorted(
                {
                    developer_program['bank_id']
                    for developer_program in developer_programs
                }
            ),
            'programs': [
                _serialize_developer_mortgage_program(developer_program)
                for developer_program in developer_programs
            ],
        }
    )
