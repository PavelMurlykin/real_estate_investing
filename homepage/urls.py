from django.urls import path

from react_frontend.views import react_page

app_name = 'homepage'

urlpatterns = [
    path('', react_page, name='index'),
]
