from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, AuthenticationFailed
from accounts.security import log_security_event, get_client_ip

class CustomJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        try:
            result = super().authenticate(request)
            if result is not None:
                return result
            return None
        except (InvalidToken, AuthenticationFailed) as e:
            ip = get_client_ip(request)
            log_security_event(
                user=None,
                ip_address=ip,
                action="Unauthorized Access",
                status="Failure",
                details=f"JWT Authentication failed: {str(e)}"
            )
            raise e
