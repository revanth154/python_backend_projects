import time
import logging
from django.db import connection
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger('performance')

class PerformanceLoggingMiddleware(MiddlewareMixin):
    def process_request(self, request):
        request._start_time = time.time()
        request._start_queries = len(connection.queries)

    def process_response(self, request, response):
        if not hasattr(request, '_start_time'):
            return response
            
        duration = (time.time() - request._start_time) * 1000  # ms
        queries_run = len(connection.queries) - request._start_queries
        
        user = getattr(request, 'user', None)
        user_str = user.email if user and user.is_authenticated else "Anonymous"
        
        # Log to performance.log if execution time exceeds 500 ms
        if duration > 500:
            logger.warning(
                f"SLOW RESPONSE: {request.method} {request.get_full_path()} | "
                f"User: {user_str} | Queries: {queries_run} | Execution Time: {duration:.2f}ms"
            )
            
        return response
