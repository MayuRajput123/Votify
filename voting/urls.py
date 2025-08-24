from django.urls import path
from . import views

urlpatterns = [
    path('', views.index),
    path('ballot/fetch/', views.fetch_ballot, name='fetch_ballot'),
    path('dashboard/', views.dashboard, name='voterDashboard'),
    
    # The following two lines for the old OTP system have been removed
    # path('verify/', views.verify, name='voterVerify'),
    # path('otp/resend/', views.resend_otp, name='resend_otp'),
    
    path('ballot/vote', views.show_ballot, name='show_ballot'),
    path('ballot/vote/preview', views.preview_vote, name='preview_vote'),
    path('ballot/vote/submit', views.submit_ballot, name='submit_ballot'),
    path('get_voting_results/', views.get_voting_results, name='get_voting_results'),
]
