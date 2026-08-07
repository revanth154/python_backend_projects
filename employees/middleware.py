import time
import logging
from django.http import HttpResponseForbidden
from django.template.loader import render_to_string
from employees.models import BlockedIP

logger = logging.getLogger('company_portal')
request_logger = logging.getLogger('request_logger')
security_logger = logging.getLogger('security')

class IPRestrictionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        ip = x_forwarded_for.split(',')[0].strip() if x_forwarded_for else request.META.get('REMOTE_ADDR')
        
        if BlockedIP.objects.filter(ip_address=ip).exists():
            security_logger.warning(f"SECURITY: Unauthorized Access Attempt from blocked IP: {ip} attempting to view {request.get_full_path()}")
            try:
                content = render_to_string('403.html', {
                    'error_code': '403 Forbidden',
                    'message': 'Access from your IP address has been administratively blocked.',
                    'ip': ip
                }, request=request)
                return HttpResponseForbidden(content)
            except Exception as e:
                return HttpResponseForbidden(f"403 Forbidden: Access from your IP address ({ip}) is blocked.")
                
        return self.get_response(request)


class ResponseTimeMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start_time = time.time()
        response = self.get_response(request)
        end_time = time.time()
        duration = (end_time - start_time) * 1000  # processing time in ms
        
        if duration > 500:
            logger.warning(f"Slow Response: {request.method} {request.get_full_path()} processed in {duration:.2f}ms (Threshold: 500ms)")
            
        request._processing_time_ms = duration  # Store on request object for logging middleware
        return response


class RequestLoggingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # We process response first to let ResponseTimeMiddleware populate _processing_time_ms
        response = self.get_response(request)
        
        duration = getattr(request, '_processing_time_ms', 0.0)
        user = request.user if hasattr(request, 'user') and request.user.is_authenticated else 'Anonymous'
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        ip = x_forwarded_for.split(',')[0].strip() if x_forwarded_for else request.META.get('REMOTE_ADDR')
        
        request_logger.info(
            f"IP: {ip} | User: {user} | Method: {request.method} | URL: {request.get_full_path()} | Status: {response.status_code} | Time: {duration:.2f}ms"
        )
        return response
