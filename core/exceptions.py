from rest_framework.views import exception_handler
from rest_framework.response import Response


def custom_exception_handler(exc, context):
    """Wraps every DRF error response in the HRMS standard response envelope."""
    response = exception_handler(exc, context)

    if response is not None:
        error_detail = response.data
        response.data = {
            "success": False,
            "error": {
                "code": response.status_code,
                "message": error_detail if isinstance(error_detail, str) else "Request failed",
                "details": error_detail,
            },
        }
        return response

    return Response(
        {"success": False, "error": {"code": 500, "message": "Internal server error", "details": str(exc)}},
        status=500,
    )
