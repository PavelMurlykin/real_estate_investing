from django.urls import path

from react_frontend.views import react_page

from . import selector_views

app_name = 'mortgage'

urlpatterns = [
    path('property-options/', selector_views.property_options, name='property_options'),
    path('financial-region/', selector_views.financial_region, name='financial_region'),
    path('', react_page, name='mortgage_calculator'),
    path(
        'property-cost/<int:pk>/',
        selector_views.property_cost_api,
        name='property_cost_api',
    ),
    path(
        'developer-mortgage-programs/',
        selector_views.developer_mortgage_programs_api,
        name='developer_mortgage_programs_api',
    ),
    path('calculations/', react_page, name='calculation_list'),
    path('calculations/<int:pk>/delete/', react_page, name='calculation_delete'),
    path('calculations/<int:pk>/', react_page, name='calculation_detail'),
    path('trench-calculations/', react_page, name='trench_calculation_list'),
    path('trench-calculations/<int:pk>/delete/', react_page, name='trench_calculation_delete'),
    path('trench-calculations/<int:pk>/', react_page, name='trench_calculation_detail'),
]
