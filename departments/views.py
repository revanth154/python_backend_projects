from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.cache import cache
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_cookie
from django.core.paginator import Paginator
from .models import Department
from accounts.decorators import role_required


@role_required(['ADMIN', 'HR', 'MANAGER'])
@cache_page(1800)
@vary_on_cookie
def department_list(request):
    search = request.GET.get('search', '')
    departments = Department.objects.all().order_by('name')

    if search:
        departments = departments.filter(name__icontains=search)

    # 10 Departments per page pagination
    paginator = Paginator(departments, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'departments/department_list.html', {
        'departments': page_obj,
        'search': search,
    })


@role_required(['ADMIN', 'HR'])
def department_add(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')

        Department.objects.create(name=name, description=description)
        cache.clear()  # Invalidate the cached list
        messages.success(request, 'Department added successfully!')
        return redirect('departments:department_list')

    return render(request, 'departments/department_form.html', {
        'form_title': 'Add Department',
    })


@role_required(['ADMIN', 'HR'])
def department_edit(request, pk):
    department = get_object_or_404(Department, pk=pk)

    if request.method == 'POST':
        department.name = request.POST.get('name')
        department.description = request.POST.get('description')
        department.save()
        cache.clear()  # Invalidate the cached list
        messages.success(request, 'Department updated successfully!')
        return redirect('departments:department_list')

    return render(request, 'departments/department_form.html', {
        'department': department,
        'form_title': 'Update Department',
    })


@role_required(['ADMIN', 'HR'])
def department_delete(request, pk):
    department = get_object_or_404(Department, pk=pk)

    if request.method == 'POST':
        department.delete()
        cache.clear()  # Invalidate the cached list
        messages.success(request, 'Department deleted successfully!')
        return redirect('departments:department_list')

    return render(request, 'departments/department_confirm_delete.html', {
        'department': department,
    })
