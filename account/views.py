import os
import random
import requests # You might need to run: pip install requests
import threading
from django.conf import settings
from django.shortcuts import render, redirect, reverse
from django.contrib import messages
from django.contrib.auth import login, logout
from django.utils import timezone
from datetime import timedelta

from .email_backend import EmailBackend
from .forms import CustomUserForm
from voting.forms import VoterForm
from .models import CustomUser, OTP
import trainer


# --- HELPER FUNCTION FOR SENDING OTP ---
# IMPORTANT: This is a placeholder. You must sign up for an SMS gateway service
# (like Twilio, Vonage, MSG91) and replace this with a real API call.
def send_otp_sms(mobile_number, otp_code):
    """
    Sends an OTP to the user's mobile number using an SMS gateway.
    """
    # This line is for testing ONLY. It prints the OTP to your console.
    print(f"------------------------------------------------")
    print(f"OTP for {mobile_number} is: {otp_code}")
    print(f"This is a test message. In production, this OTP would be sent via SMS.")
    print(f"------------------------------------------------")
    
    # In a real application, you would uncomment and configure code like this:
    # try:
    #     url = "https://api.smsgateway.com/send" # The API endpoint of your provider
    #     params = {
    #         'apikey': 'YOUR_API_KEY_HERE',
    #         'to': mobile_number,
    #         'message': f'Your verification code for Votify is {otp_code}. It is valid for 10 minutes.',
    #         'senderid': 'VOTIFY'
    #     }
    #     response = requests.get(url, params=params)
    #     return response.status_code == 200
    # except Exception as e:
    #     print(f"Error sending OTP via SMS gateway: {e}")
    #     return False
        
    return True # We return True to simulate a successful send during testing.


def account_login(request):
    if request.user.is_authenticated:
        if request.user.user_type == '1':
            return redirect(reverse("adminDashboard"))
        else:
            return redirect(reverse("voterDashboard"))

    if request.method == 'POST':
        user = EmailBackend.authenticate(request, username=request.POST.get('email'), password=request.POST.get('password'))
        if user is not None:
            # Check if the user's account is active
            if not user.is_active:
                messages.error(request, "Your account is not active. Please complete mobile verification.")
                return redirect(reverse("account_login"))
            
            login(request, user)
            if user.user_type == '1':
                return redirect(reverse("adminDashboard"))
            else:
                return redirect(reverse("voterDashboard"))
        else:
            messages.error(request, "Invalid credentials or account not verified.")
            return redirect("/")

    return render(request, "voting/login.html")


def account_register(request):
    userForm = CustomUserForm(request.POST or None, request.FILES or None)
    voterForm = VoterForm(request.POST or None, request.FILES or None)
    
    context = {'form1': userForm, 'form2': voterForm}
    
    if request.method == 'POST':
        face_images = [request.FILES[f'face_image_{i}'] for i in range(1, 11) if f'face_image_{i}' in request.FILES]
        
        if len(face_images) != 10:
            messages.error(request, "Please upload exactly 10 face images.")
            return render(request, "voting/reg.html", context)
        
        if userForm.is_valid() and voterForm.is_valid():
            # Save user but set as inactive until OTP verification
            user = userForm.save(commit=False)
            user.is_active = False  # Deactivate account until verified
            user.save()

            voter = voterForm.save(commit=False)
            voter.admin = user
            voter.save()

            unique_folder_name = f"{user.last_name} {user.first_name}"
            user_face_folder = os.path.join(settings.BASE_DIR, 'user_faces', unique_folder_name)
            os.makedirs(user_face_folder, exist_ok=True)
            
            try:
                for i, image in enumerate(face_images, 1):
                    image_path = os.path.join(user_face_folder, f'face_image_{i}.jpg')
                    with open(image_path, 'wb+') as destination:
                        for chunk in image.chunks():
                            destination.write(chunk)
                
                mobile_number = userForm.cleaned_data['mobile_number']
                otp_code = str(random.randint(100000, 999999))

                OTP.objects.update_or_create(
                    mobile_number=mobile_number,
                    defaults={'otp_code': otp_code, 'created_at': timezone.now()}
                )

                if send_otp_sms(mobile_number, otp_code):
                    messages.success(request, f"Registration successful! An OTP has been sent to {mobile_number}.")
                    request.session['registration_mobile'] = mobile_number
                    return redirect(reverse('verify_otp'))
                else:
                    user.delete()
                    messages.error(request, "Failed to send OTP. Please check the mobile number and try again.")

            except Exception as e:
                user.delete()
                messages.error(request, f"An error occurred during registration: {str(e)}")
        
        else:
            messages.error(request, "Provided data failed validation. Please check the form for errors.")
    
    return render(request, "voting/reg.html", context)


# New view for handling OTP verification
def verify_otp(request):
    mobile_number = request.session.get('registration_mobile')
    if not mobile_number:
        messages.error(request, "Session expired or invalid. Please register again.")
        return redirect(reverse('account_register'))

    if request.method == 'POST':
        entered_otp = request.POST.get('otp')
        if not entered_otp:
            messages.error(request, "Please enter the OTP.")
            return render(request, 'account/verify_otp.html', {'mobile_number': mobile_number})

        try:
            otp_record = OTP.objects.get(mobile_number=mobile_number)
            
            # Check if OTP is expired (e.g., 10 minutes validity)
            if otp_record.created_at < timezone.now() - timedelta(minutes=10):
                messages.error(request, "OTP has expired. Please register again to get a new one.")
                return redirect(reverse('account_register'))

            if otp_record.otp_code == entered_otp:
                user = CustomUser.objects.get(mobile_number=mobile_number)
                user.is_active = True
                user.is_mobile_verified = True
                user.save()

                otp_record.delete()
                del request.session['registration_mobile']

                # Start face training in the background after successful verification
                threading.Thread(target=trainer.encode).start()

                messages.success(request, "Mobile number verified successfully! You can now log in.")
                return redirect(reverse('account_login'))
            else:
                messages.error(request, "Invalid OTP. Please try again.")

        except OTP.DoesNotExist:
            messages.error(request, "An error occurred. Please try registering again.")
            return redirect(reverse('account_register'))
        except CustomUser.DoesNotExist:
            messages.error(request, "Could not find a user for this mobile number. Please register again.")
            return redirect(reverse('account_register'))

    return render(request, 'account/verify_otp.html', {'mobile_number': mobile_number})


def account_logout(request):
    if request.user.is_authenticated:
        logout(request)
        messages.success(request, "You have been logged out successfully.")
    return redirect(reverse("account_login"))
