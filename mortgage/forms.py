from django import forms

from location.models import City, District, Location
from property.location_context import (
    building_geography_prefetch, geography_prefetch, locality_filter,
)
from property.models import (
    ApartmentDecoration, ApartmentLayout, Developer, RealEstateComplex,
    RealEstateComplexBuilding,
)

from .location_fields import validate_calculator_locations


class ManualPropertyForm(forms.Form):
    """Validate the location and required catalog fields of a manual apartment."""

    OBJECT_REGION_LOCATION = forms.ModelChoiceField(
        queryset=Location.objects.filter(location_type__category='region'), required=False,
    )
    OBJECT_DISTRICT_LOCATION = forms.ModelChoiceField(
        queryset=Location.objects.filter(location_type__category='district'), required=False,
    )
    OBJECT_LOCALITY = forms.ModelChoiceField(
        queryset=Location.objects.filter(locality_filter()), required=False,
    )
    OBJECT_CITY = forms.ModelChoiceField(queryset=City.objects.all(), required=False)
    OBJECT_DISTRICT = forms.ModelChoiceField(queryset=District.objects.all(), required=False)
    OBJECT_DEVELOPER = forms.ModelChoiceField(queryset=Developer.objects.all(), required=False)
    OBJECT_COMPLEX = forms.ModelChoiceField(queryset=RealEstateComplex.objects.all(), required=False)
    OBJECT_BUILDING = forms.ModelChoiceField(
        queryset=RealEstateComplexBuilding.objects.select_related('real_estate_complex'),
        required=False,
    )
    OBJECT_APARTMENT_NUMBER = forms.CharField(max_length=50, required=False)
    OBJECT_AREA = forms.DecimalField(
        min_value=0, max_digits=10, decimal_places=2, required=False,
    )
    OBJECT_LAYOUT = forms.ModelChoiceField(queryset=ApartmentLayout.objects.all(), required=False)
    OBJECT_FLOOR = forms.IntegerField(required=False)
    OBJECT_DECORATION = forms.ModelChoiceField(
        queryset=ApartmentDecoration.objects.all(), required=False,
    )

    required_property_fields = (
        'OBJECT_DEVELOPER', 'OBJECT_COMPLEX', 'OBJECT_BUILDING',
        'OBJECT_APARTMENT_NUMBER', 'OBJECT_AREA', 'OBJECT_LAYOUT', 'OBJECT_FLOOR',
        'OBJECT_DECORATION',
    )

    def __init__(self, data):
        """Use the effective building geography for unspecified input fields."""
        data = data.copy()
        building_identifier = data.get('OBJECT_BUILDING')
        if building_identifier is not None:
            building = self.base_fields['OBJECT_BUILDING'].queryset.prefetch_related(
                geography_prefetch('real_estate_complex__'), building_geography_prefetch(),
            ).filter(pk=building_identifier).first()
            if building is not None:
                geography = building.geography
                data.setdefault('OBJECT_REGION_LOCATION', geography.region_location_id)
                data.setdefault('OBJECT_DISTRICT_LOCATION', geography.district_location_id)
                data.setdefault('OBJECT_LOCALITY', geography.locality_id)
                data.setdefault('OBJECT_DEVELOPER', building.real_estate_complex.developer_id)
                data.setdefault('OBJECT_COMPLEX', building.real_estate_complex_id)
        super().__init__(data)

    def has_manual_property_data(self):
        """Return whether the submitted data describes a new property."""
        return any(
            self.cleaned_data.get(field)
            for field in (*self.required_property_fields, 'OBJECT_CITY', 'OBJECT_DISTRICT')
        )

    def clean(self):
        """Require a complete property and consistent geographic and catalog links."""
        cleaned_data = super().clean()
        validate_calculator_locations(self, cleaned_data)
        if not self.has_manual_property_data():
            return cleaned_data

        for field in self.required_property_fields:
            if not cleaned_data.get(field):
                self.add_error(field, 'Заполните поле для сохранения нового объекта.')

        city = cleaned_data.get('OBJECT_CITY')
        district = cleaned_data.get('OBJECT_DISTRICT')
        complex_object = cleaned_data.get('OBJECT_COMPLEX')
        if city and district and district.city_id != city.pk:
            self.add_error('OBJECT_DISTRICT', 'Выбранный район не относится к выбранному городу.')
        if district and complex_object and complex_object.district_id != district.pk:
            self.add_error('OBJECT_COMPLEX', 'Выбранный ЖК не относится к выбранному району.')
        return cleaned_data
