from django.urls import path

from react_frontend.views import react_page

app_name = 'location'

urlpatterns = [
    path('', react_page, name='location_catalog'),
]
