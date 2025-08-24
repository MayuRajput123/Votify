"""e_voting URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/3.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
"""e_voting URL Configuration"""
from django.contrib import admin
from django.urls import path, include
from django.conf.urls.static import static
from . import settings
from account import views as account_views # Import the account views

urlpatterns = [
    # --- UPDATED URLS ---
    # The root of the website will now be the login page.
    path('', account_views.account_login, name='home'), 
    
    # All account-related URLs will be under the /account/ prefix.
    path('account/', include('account.urls')),
    
    # Your other app URLs remain the same.
    path('admin/', admin.site.urls),
    path('administrator/', include('administrator.urls')),
    path('voting/', include('voting.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

