from django.urls import path

from react_frontend.views import react_page

app_name = 'users'

urlpatterns = [
    path('register/', react_page, name='register'),
    path('login/', react_page, name='login'),
    path('profile/edit/', react_page, name='profile_edit'),
    path('password/change/', react_page, name='password_change'),
    path('password/change/done/', react_page, name='password_change_done'),
    path('password/reset/', react_page, name='password_reset'),
    path('password/reset/done/', react_page, name='password_reset_done'),
    path('password/reset/<uidb64>/<token>/', react_page, name='password_reset_confirm'),
    path('password/reset/complete/', react_page, name='password_reset_complete'),
]
