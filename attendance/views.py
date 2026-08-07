from django.shortcuts import render
from django.core.paginator import Paginator
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_cookie
from django.db.models import Q
from accounts.decorators import role_required
from .models import Attendance

@role_required(['ADMIN', 'HR', 'MANAGER'])
@cache_page(600)
@vary_on_cookie
def attendance_list(request):
    search = request.GET.get('search', '').strip()
    status = request.GET.get('status', '').strip()
    
    # Query optimization: select employee and their department to prevent N+1 queries
    attendance_qs = Attendance.objects.select_related('employee', 'employee__department').all()
    
    if search:
        attendance_qs = attendance_qs.filter(
            Q(employee__first_name__icontains=search) |
            Q(employee__last_name__icontains=search) |
            Q(employee__employee_id__icontains=search)
        )
        
    if status:
        attendance_qs = attendance_qs.filter(status=status)
        
    attendance_qs = attendance_qs.order_by('-date', 'employee__last_name')
    
    # 50 records per page
    paginator = Paginator(attendance_qs, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    query_params = request.GET.copy()
    if 'page' in query_params:
        del query_params['page']
        
    return render(request, 'attendance/attendance_list.html', {
        'page_obj': page_obj,
        'search': search,
        'selected_status': status,
        'query_params': query_params.urlencode(),
    })
