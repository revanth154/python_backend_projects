from rest_framework.views import exception_handler
from rest_framework.response import Response


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        response.data = {
            'success': False,
            'message': 'Request failed',
            'errors': response.data,
        }
        return response
    return Response(
        {'success': False, 'message': 'Internal server error', 'errors': str(exc)},
        status=500,
    )


class BusinessLogicError(Exception):
    """Raised for domain-level validation failures that should return 400."""
    pass
