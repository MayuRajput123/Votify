from django.urls import path
from . import views

# This app is included under the /account/ prefix
urlpatterns = [
    # The URL will be /account/login/
    path('login/', views.account_login, name="account_login"),
    
    # The URL will be /account/register/
    path('register/', views.account_register, name="account_register"),
    
    # The URL will be /account/logout/
    path('logout/', views.account_logout, name="account_logout"),
    
    # The URL will be /account/verify-otp/
    path('verify-otp/', views.verify_otp, name="verify_otp"),
]
