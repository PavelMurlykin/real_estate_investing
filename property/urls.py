from django.urls import path

from react_frontend.views import react_page

app_name = 'property'

urlpatterns = [
    path('dictionaries/', react_page, name='dictionary_catalog'),
    path('company-groups/', react_page, name='company_group_list'),
    path('company-groups/create/', react_page, name='company_group_create'),
    path('company-groups/<int:pk>/update/', react_page, name='company_group_update'),
    path('company-groups/<int:pk>/delete/', react_page, name='company_group_delete'),
    path('developers/', react_page, name='developer_list'),
    path('developers/create/', react_page, name='developer_create'),
    path('developers/import-registry/', react_page, name='developer_registry_import'),
    path('developers/<int:pk>/update/', react_page, name='developer_update'),
    path('developers/<int:pk>/delete/', react_page, name='developer_delete'),
    path('complexes/', react_page, name='complex_list'),
    path('complexes/create/', react_page, name='complex_create'),
    path('complexes/<int:pk>/update/', react_page, name='complex_update'),
    path('complexes/<int:pk>/', react_page, name='complex_detail'),
    path('complexes/<int:pk>/delete/', react_page, name='complex_delete'),
    path('', react_page, name='list'),
    path('create/', react_page, name='create'),
    path('<int:pk>/', react_page, name='detail'),
    path('<int:pk>/update/', react_page, name='update'),
    path('<int:pk>/delete/', react_page, name='delete'),
]
