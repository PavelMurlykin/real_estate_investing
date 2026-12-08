from django.http import JsonResponse
from django.views import View
from property.models import RealEstateComplex
from users.roles import CatalogManagementRequiredMixin


class DeveloperMortgageProgramComplexOptionsView(
    CatalogManagementRequiredMixin, View
):
    """Возвращает ограниченный список ЖК выбранной группы компаний."""

    maximum_options = 500

    def get(self, request, *args, **kwargs):
        """Возвращает JSON с ЖК и застройщиками выбранной группы."""
        company_group_id = request.GET.get('company_group_id', '')
        if not company_group_id.isdecimal():
            return JsonResponse({'complexes': []})

        complexes = (
            RealEstateComplex.objects.select_related('developer')
            .filter(developer__company_group_id=company_group_id)
            .order_by('name', 'developer__name')[: self.maximum_options]
        )
        return JsonResponse(
            {
                'complexes': [
                    {
                        'id': real_estate_complex.pk,
                        'label': (
                            f'{real_estate_complex.name} '
                            f'({real_estate_complex.developer.name})'
                        ),
                    }
                    for real_estate_complex in complexes
                ]
            }
        )
