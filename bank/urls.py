from django.urls import path

from react_frontend.views import react_page

from .views import DeveloperMortgageProgramComplexOptionsView

app_name = 'bank'

urlpatterns = [
    path('', react_page, name='catalog'),
    path('banks/create/', react_page, name='bank_create'),
    path('banks/<int:pk>/', react_page, name='bank_detail'),
    path('banks/<int:pk>/edit/', react_page, name='bank_update'),
    path('developer-programs/', react_page, name='developer_mortgage_program_list'),
    path('developer-programs/create/', react_page, name='developer_mortgage_program_create'),
    path('developer-programs/import/', react_page, name='developer_mortgage_program_import'),
    path('developer-programs/<int:pk>/edit/', react_page, name='developer_mortgage_program_update'),
    path('developer-programs/<int:pk>/delete/', react_page, name='developer_mortgage_program_delete'),
    path(
        'developer-programs/complex-options/',
        DeveloperMortgageProgramComplexOptionsView.as_view(),
        name='developer_mortgage_program_complex_options',
    ),
    path('key-rate/', react_page, name='key_rate_list'),
]
