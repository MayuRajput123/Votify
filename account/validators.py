import re
from django.core.exceptions import ValidationError

class CustomPasswordValidator:
    """
    A custom validator to enforce strong password policies.
    """
    def validate(self, password, user=None):
        if len(password) < 8:
            raise ValidationError("Password must contain at least 8 characters.")
        
        if not re.search(r'[A-Z]', password):
            raise ValidationError("Password must contain at least one uppercase letter.")
            
        if not re.search(r'[a-z]', password):
            raise ValidationError("Password must contain at least one lowercase letter.")
            
        if not re.search(r'[0-9]', password):
            raise ValidationError("Password must contain at least one number.")
            
        if not re.search(r'[\W_]', password): # Checks for any non-alphanumeric character
            raise ValidationError("Password must contain at least one special character (e.g., !@#$%).")

    def get_help_text(self):
        return (
            "Your password must contain at least 8 characters, including at least "
            "one uppercase letter, one lowercase letter, one number, and one special character."
        )
