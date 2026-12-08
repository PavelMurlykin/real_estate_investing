from django.urls import path

from .views import react_page, redirect_bookmark

app_name = 'react_frontend'

urlpatterns = [
    path('users/password/reset/confirm/', react_page, name='password_reset_form'),
    path('property/dictionaries/<slug:dictionary>/', react_page, name='dictionary'),
    path('property/dictionaries/<slug:dictionary>/<int:pk>/edit/', react_page, name='dictionary_edit'),
    path('locations/<slug:dictionary>/', react_page, name='location_dictionary'),
    path('locations/<slug:dictionary>/<int:pk>/edit/', react_page, name='location_dictionary_edit'),
    path('bank/mortgage-programs/', react_page, name='mortgage_programs'),
    path('bank/mortgage-programs/new/', react_page, name='mortgage_program_create'),
    path('bank/mortgage-programs/<int:pk>/', react_page, name='mortgage_program_detail'),
    path('bank/mortgage-programs/<int:pk>/edit/', react_page, name='mortgage_program_edit'),
    path('bank/developer-programs/<int:pk>/', react_page, name='developer_program_detail'),
    path('mortgage/trench/', react_page, name='trench_calculator'),
]

# Bookmarks made while React had its own URL prefix.
BOOKMARK_DESTINATIONS = {
    '': 'homepage:index',
    'login/': 'users:login',
    'register/': 'users:register',
    'profile/': 'users:profile_edit',
    'password/change/': 'users:password_change',
    'password/reset/': 'users:password_reset',
    'password/reset/confirm/': 'react_frontend:password_reset_form',
    'password/reset/<uidb64>/<token>/': 'users:password_reset_confirm',
    'properties/': 'property:list',
    'properties/new/': 'property:create',
    'properties/<int:pk>/': 'property:detail',
    'properties/<int:pk>/edit/': 'property:update',
    'company-groups/': 'property:company_group_list',
    'company-groups/new/': 'property:company_group_create',
    'company-groups/<int:pk>/edit/': 'property:company_group_update',
    'developers/': 'property:developer_list',
    'developers/new/': 'property:developer_create',
    'developers/<int:pk>/edit/': 'property:developer_update',
    'complexes/': 'property:complex_list',
    'complexes/new/': 'property:complex_create',
    'complexes/<int:pk>/': 'property:complex_detail',
    'complexes/<int:pk>/edit/': 'property:complex_update',
    'dictionaries/<slug:dictionary>/': 'react_frontend:dictionary',
    'dictionaries/<slug:dictionary>/<int:pk>/edit/': 'react_frontend:dictionary_edit',
    'locations/<slug:dictionary>/': 'react_frontend:location_dictionary',
    'locations/<slug:dictionary>/<int:pk>/edit/': 'react_frontend:location_dictionary_edit',
    'banks/': 'bank:catalog',
    'banks/new/': 'bank:bank_create',
    'banks/<int:pk>/': 'bank:bank_detail',
    'banks/<int:pk>/edit/': 'bank:bank_update',
    'mortgage-programs/': 'react_frontend:mortgage_programs',
    'mortgage-programs/new/': 'react_frontend:mortgage_program_create',
    'mortgage-programs/<int:pk>/': 'react_frontend:mortgage_program_detail',
    'mortgage-programs/<int:pk>/edit/': 'react_frontend:mortgage_program_edit',
    'developer-programs/': 'bank:developer_mortgage_program_list',
    'developer-programs/new/': 'bank:developer_mortgage_program_create',
    'developer-programs/<int:pk>/': 'react_frontend:developer_program_detail',
    'developer-programs/<int:pk>/edit/': 'bank:developer_mortgage_program_update',
    'key-rate/': 'bank:key_rate_list',
    'customers/': 'customer:list',
    'customers/new/': 'customer:create',
    'customers/<int:pk>/': 'customer:detail',
    'customers/<int:pk>/edit/': 'customer:update',
    'mortgage/': 'mortgage:mortgage_calculator',
    'mortgage/trench/': 'react_frontend:trench_calculator',
    'mortgage/calculations/': 'mortgage:calculation_list',
    'mortgage/calculations/<int:pk>/': 'mortgage:calculation_detail',
    'mortgage/trench/calculations/': 'mortgage:trench_calculation_list',
    'mortgage/trench/calculations/<int:pk>/': 'mortgage:trench_calculation_detail',
}

urlpatterns += [
    path(f'app/{route}', redirect_bookmark, {'destination': destination})
    for route, destination in BOOKMARK_DESTINATIONS.items()
]
