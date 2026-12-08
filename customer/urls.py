from django.urls import path

from react_frontend.views import react_page

from .views import CustomerCalculationsWordExportView

app_name = 'customer'

urlpatterns = [
    path('', react_page, name='list'),
    path('create/', react_page, name='create'),
    path('<int:pk>/', react_page, name='detail'),
    path(
        '<int:pk>/calculations/export-word/',
        CustomerCalculationsWordExportView.as_view(),
        name='calculations_export_word',
    ),
    path('<int:pk>/update/', react_page, name='update'),
    path('<int:pk>/delete/', react_page, name='delete'),
]
