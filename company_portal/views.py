from django.shortcuts import render

def error_403(request, exception=None):
    context = {
        'error_code': '403 Forbidden',
        'message': 'You do not have permission to access this resource or page.',
        'description': 'If you believe this is in error, please contact your administrator.'
    }
    return render(request, '403.html', context, status=403)

def error_404(request, exception=None):
    context = {
        'error_code': '404 Not Found',
        'message': 'The page or resource you are looking for does not exist.',
        'description': 'It might have been moved, deleted, or you may have mistyped the URL.'
    }
    return render(request, '404.html', context, status=404)

def error_500(request):
    context = {
        'error_code': '500 Server Error',
        'message': 'An internal error occurred on our servers.',
        'description': 'We have logged the issue and are working to resolve it. Please try again later.'
    }
    return render(request, '500.html', context, status=500)
