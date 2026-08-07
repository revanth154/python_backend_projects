import secrets
from django.core.cache import cache
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken

User = get_user_model()

def blacklist_user_tokens(user):
    """
    Blacklist all outstanding refresh tokens for the given user.
    Called on password change / password reset.
    """
    try:
        tokens = OutstandingToken.objects.filter(user=user)
        for token in tokens:
            BlacklistedToken.objects.get_or_create(token=token)
    except Exception:
        # If token_blacklist is not loaded or configured correctly, degrade gracefully
        pass

def generate_forgot_password_token(user):
    """
    Generates a secure random reset token and stores it in cache for 15 minutes,
    mapped to the user's ID.
    """
    token = secrets.token_urlsafe(32)
    # Store user ID mapped to this token in cache for exactly 15 minutes (900 seconds)
    cache.set(f"password_reset_token_{token}", user.id, timeout=900)
    return token

def verify_and_consume_reset_token(token):
    """
    Verifies if a reset token is valid. If valid, returns the User and consumes (deletes) the token.
    """
    cache_key = f"password_reset_token_{token}"
    user_id = cache.get(cache_key)
    if not user_id:
        return None
    
    try:
        user = User.objects.get(id=user_id)
        # Delete token from cache once verified to prevent multiple uses
        cache.delete(cache_key)
        return user
    except User.DoesNotExist:
        return None
