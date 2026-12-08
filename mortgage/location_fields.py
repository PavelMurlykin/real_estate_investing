from location.models import LegacyLocationMapping
from property.location_filters import apply_location_scopes
from property.models import RealEstateComplexBuilding


def validate_calculator_locations(form, cleaned_data):
    """Validate every submitted scope against the effective building territory."""
    building = cleaned_data.get('OBJECT_BUILDING')
    scopes = {
        parameter: cleaned_data[field].pk
        for field, parameter in [
            ('OBJECT_REGION_LOCATION', 'regionLocationId'),
            ('OBJECT_DISTRICT_LOCATION', 'districtLocationId'),
            ('OBJECT_LOCALITY', 'localityId'),
        ] if cleaned_data.get(field)
    }
    if building and scopes and not apply_location_scopes(
        RealEstateComplexBuilding.objects.filter(pk=building.pk), scopes,
        buildings=True, prefix='',
    ).exists():
        form.add_error('OBJECT_BUILDING', 'Корпус не относится к выбранной территории.')
    if building:
        complex_object = building.real_estate_complex
        for field_name, expected in [
            ('OBJECT_COMPLEX', complex_object.pk),
            ('OBJECT_DEVELOPER', complex_object.developer_id),
        ]:
            if cleaned_data.get(field_name) and cleaned_data[field_name].pk != expected:
                form.add_error(field_name, 'Выбранная запись не соответствует корпусу.')


def financial_region_identifier(region_location_id):
    """Resolve a canonical region to its unique legacy financial identifier."""
    identifiers = list(LegacyLocationMapping.objects.filter(
        model_name='region', location_id=region_location_id,
    ).values_list('legacy_id', flat=True).distinct()[:2])
    return identifiers[0] if len(identifiers) == 1 else None
