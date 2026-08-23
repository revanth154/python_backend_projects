from rest_framework.response import Response


def success_response(data=None, message="Success", status_code=200, extra=None):
    payload = {"success": True, "message": message, "data": data}
    if extra:
        payload.update(extra)
    return Response(payload, status=status_code)


def error_response(message="Error", errors=None, status_code=400):
    return Response({"success": False, "message": message, "errors": errors}, status=status_code)
