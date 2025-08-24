from django.utils.deprecation import MiddlewareMixin
from django.urls import reverse, resolve
from django.shortcuts import redirect
from django.contrib import messages


class AccountCheckMiddleWare(MiddlewareMixin):
    def process_view(self, request, view_func, view_args, view_kwargs):
        # If a user is logged in, their access is already handled by other parts
        # of your original middleware. We will let them pass.
        if request.user.is_authenticated:
            return None

        # --- This logic is ONLY for guests (not logged-in users) ---
        
        # Get the name of the URL the user is trying to access (e.g., 'account_login')
        try:
            current_url_name = resolve(request.path_info).url_name
        except:
            # If the URL doesn't have a name, let it pass
            return None

        # List of URL names that guests are ALWAYS allowed to see
        allowed_guest_urls = [
            'home',
            'account_login',
            'account_register',
            'verify_otp',
        ]

        # If the current page is one of the allowed pages, do nothing.
        if current_url_name in allowed_guest_urls:
            return None
        
        # If it's any other page, block them and redirect to the login page.
        else:
            messages.error(request, "You need to be logged in to perform this operation")
            return redirect(reverse('account_login'))
