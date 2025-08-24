from django import forms
from .models import CustomUser
from django.contrib.auth.hashers import make_password
# --- Import the password validation function ---
from django.contrib.auth.password_validation import validate_password


class FormSettings(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(FormSettings, self).__init__(*args, **kwargs)
        # Add a common class to all form fields for styling
        for field in self.visible_fields():
            field.field.widget.attrs['class'] = 'form-control'


class CustomUserForm(FormSettings):
    email = forms.EmailField(required=True)
    password = forms.CharField(widget=forms.PasswordInput)
    
    mobile_number = forms.CharField(
        required=True, 
        label="Mobile Number",
        min_length=10,
        max_length=10,
        widget=forms.TextInput(attrs={'placeholder': 'e.g., 9876543210'}),
        help_text="Enter your 10-digit mobile number."
    )

    widget = {
        'password': forms.PasswordInput(),
    }

    def __init__(self, *args, **kwargs):
        super(CustomUserForm, self).__init__(*args, **kwargs)
        if kwargs.get('instance'):
            instance = kwargs.get('instance').__dict__
            self.fields['password'].required = False
            for field in CustomUserForm.Meta.fields:
                if field in self.fields:
                    self.fields[field].initial = instance.get(field)
            if self.instance.pk is not None:
                self.fields['password'].widget.attrs['placeholder'] = "Fill this only if you wish to update password"
        else:
            self.fields['first_name'].required = True
            self.fields['last_name'].required = True

    def clean_email(self, *args, **kwargs):
        formEmail = self.cleaned_data['email'].lower()
        if self.instance.pk is None:  # Insert
            if CustomUser.objects.filter(email=formEmail).exists():
                raise forms.ValidationError(
                    "The given email is already registered")
        else:  # Update
            dbEmail = self.Meta.model.objects.get(
                id=self.instance.pk).email.lower()
            if dbEmail != formEmail:  # There has been changes
                if CustomUser.objects.filter(email=formEmail).exists():
                    raise forms.ValidationError(
                        "The given email is already registered")
        return formEmail
    
    def clean_mobile_number(self):
        mobile = self.cleaned_data.get('mobile_number')
        if not mobile.isdigit() or len(mobile) != 10:
             raise forms.ValidationError("Please enter a valid 10-digit mobile number.")
        
        if CustomUser.objects.filter(mobile_number=mobile).exists():
            raise forms.ValidationError("This mobile number is already registered.")
        return mobile

    # --- UPDATED clean_password METHOD ---
    def clean_password(self):
        password = self.cleaned_data.get("password")

        # Handle the case where an existing user is being updated but not changing their password.
        if self.instance.pk is not None and not password:
            return self.instance.password

        # For new users or password changes, validate the password against the rules in settings.py
        try:
            validate_password(password, self.instance)
        except forms.ValidationError as e:
            # Re-raise the validation error so the form can display it to the user.
            raise forms.ValidationError(e.messages)

        # If validation is successful, return the hashed password.
        return make_password(password)

    class Meta:
        model = CustomUser
        fields = ['last_name', 'first_name', 'email', 'mobile_number', 'password']
