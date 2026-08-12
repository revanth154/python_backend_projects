import csv
from decimal import Decimal
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import Avg, Count, Q
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from employees.models import Employee
from .forms import (
    GoalAssignForm,
    HRDecisionForm,
    IncrementRecommendationForm,
    ManagerEvaluationFormSet,
    OverallCommentsForm,
    PromotionRecommendationForm,
    SelfAppraisalFormSet,
)
from .models import (
    Goal,
    HRReview,
    IncrementRecommendation,
    PerformanceCycle,
    PerformanceReview,
    PromotionRecommendation,
)


def _employee(request):
    """Fetch the Employee record tied to the logged-in user, or None."""
    return getattr(request.user, "employee", None)


def role_required(*roles):
    """Restrict a view to Employee.role in `roles` (e.g. 'manager', 'hr', 'admin')."""
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapped(request, *args, **kwargs):
            emp = _employee(request)
            if emp is None or emp.role not in roles:
                return HttpResponseForbidden("You do not have access to this page.")
            return view_func(request, *args, **kwargs)
        return wrapped
    return decorator


# ---------------------------------------------------------------------------
# Goal Assignment (Manager/HR/Admin assigns KPIs/OKRs/goals to employees)
# ---------------------------------------------------------------------------

@role_required("manager", "hr", "admin")
def goal_assign(request):
    if request.method == "POST":
        form = GoalAssignForm(request.POST)
        if form.is_valid():
            goal = form.save(commit=False)
            goal.assigned_by = _employee(request)
            try:
                goal.full_clean()
            except ValidationError as e:
                form.add_error(None, e)
            else:
                goal.save()
                messages.success(request, f"Goal '{goal.title}' assigned to {goal.employee}.")
                return redirect("goal_list")
    else:
        form = GoalAssignForm()
    return render(request, "performance/goal_assign.html", {"form": form})


@login_required
def goal_list(request):
    emp = _employee(request)
    qs = Goal.objects.select_related("employee", "performance_cycle")
    if emp and emp.role == "employee":
        qs = qs.filter(employee=emp)
    elif emp and emp.role == "manager":
        qs = qs.filter(Q(employee__manager=emp) | Q(employee=emp))
    return render(request, "performance/goal_list.html", {"goals": qs})


# ---------------------------------------------------------------------------
# Self Appraisal
# ---------------------------------------------------------------------------

@login_required
def self_appraisal(request, cycle_id):
    emp = _employee(request)
    cycle = get_object_or_404(PerformanceCycle, pk=cycle_id)
    review, _ = PerformanceReview.objects.get_or_create(employee=emp, performance_cycle=cycle)
    goals_qs = Goal.objects.filter(employee=emp, performance_cycle=cycle)

    if request.method == "POST":
        formset = SelfAppraisalFormSet(request.POST, queryset=goals_qs)
        overall_form = OverallCommentsForm(request.POST)
        if formset.is_valid() and overall_form.is_valid():
            formset.save()
            try:
                review.submit_self_appraisal(overall_form.cleaned_data["comments"])
            except ValidationError as e:
                messages.error(request, str(e))
            else:
                messages.success(request, "Self appraisal submitted.")
                return redirect("goal_list")
    else:
        formset = SelfAppraisalFormSet(queryset=goals_qs)
        overall_form = OverallCommentsForm(initial={"comments": review.self_comments})

    return render(request, "performance/self_appraisal.html", {
        "formset": formset, "overall_form": overall_form, "cycle": cycle,
    })


# ---------------------------------------------------------------------------
# Manager Evaluation
# ---------------------------------------------------------------------------

@role_required("manager", "admin")
def manager_evaluation(request, employee_id, cycle_id):
    manager = _employee(request)
    employee = get_object_or_404(Employee, pk=employee_id)
    cycle = get_object_or_404(PerformanceCycle, pk=cycle_id)
    review, _ = PerformanceReview.objects.get_or_create(employee=employee, performance_cycle=cycle)
    goals_qs = Goal.objects.filter(employee=employee, performance_cycle=cycle)

    if request.method == "POST":
        formset = ManagerEvaluationFormSet(request.POST, queryset=goals_qs)
        overall_form = OverallCommentsForm(request.POST)
        if formset.is_valid() and overall_form.is_valid():
            formset.save()
            try:
                review.submit_manager_evaluation(overall_form.cleaned_data["comments"])
            except ValidationError as e:
                messages.error(request, str(e))
            else:
                messages.success(request, f"Manager evaluation submitted for {employee}.")
                return redirect("goal_list")
    else:
        formset = ManagerEvaluationFormSet(queryset=goals_qs)
        overall_form = OverallCommentsForm(initial={"comments": review.manager_comments})

    return render(request, "performance/manager_evaluation.html", {
        "formset": formset, "overall_form": overall_form, "employee": employee, "cycle": cycle,
    })


# ---------------------------------------------------------------------------
# HR Review
# ---------------------------------------------------------------------------

@role_required("hr", "admin")
def hr_review_queue(request):
    reviews = PerformanceReview.objects.filter(
        status=PerformanceReview.Status.MANAGER_REVIEWED
    ).select_related("employee", "performance_cycle")
    return render(request, "performance/hr_review_queue.html", {"reviews": reviews})


@role_required("hr", "admin")
def hr_review_detail(request, review_id):
    review = get_object_or_404(PerformanceReview, pk=review_id)
    hr_review, _ = HRReview.objects.get_or_create(performance_review=review)
    hr = _employee(request)

    if request.method == "POST":
        form = HRDecisionForm(request.POST)
        if form.is_valid():
            comments = form.cleaned_data["comments"]
            if form.cleaned_data["decision"] == "approve":
                hr_review.approve(reviewed_by=hr, comments=comments)
                messages.success(request, "HR approval recorded.")
            else:
                hr_review.send_back(reviewed_by=hr, comments=comments)
                messages.info(request, "Sent back to manager for revision.")
            return redirect("hr_review_queue")
    else:
        form = HRDecisionForm()

    return render(request, "performance/hr_review_detail.html", {
        "review": review, "hr_review": hr_review, "form": form,
    })


# ---------------------------------------------------------------------------
# Final Rating
# ---------------------------------------------------------------------------

@role_required("hr", "admin")
def publish_final_rating(request, review_id):
    review = get_object_or_404(PerformanceReview, pk=review_id)
    if request.method == "POST":
        try:
            review.publish_final_rating()
        except ValidationError as e:
            messages.error(request, str(e))
        else:
            messages.success(request, f"Final rating published: {review.final_rating}")
        return redirect("hr_review_queue")
    return render(request, "performance/publish_final_rating.html", {"review": review})


# ---------------------------------------------------------------------------
# Promotion & Increment Recommendations
# ---------------------------------------------------------------------------

@role_required("manager", "hr", "admin")
def promotion_recommend(request, review_id):
    review = get_object_or_404(PerformanceReview, pk=review_id)
    instance = getattr(review, "promotion_recommendation", None)
    if request.method == "POST":
        form = PromotionRecommendationForm(request.POST, instance=instance)
        if form.is_valid():
            rec = form.save(commit=False)
            rec.performance_review = review
            rec.recommended_by = _employee(request)
            rec.save()
            review.promotion_recommended = True
            review.save(update_fields=["promotion_recommended", "updated_at"])
            messages.success(request, "Promotion recommendation saved.")
            return redirect("goal_list")
    else:
        form = PromotionRecommendationForm(instance=instance)
    return render(request, "performance/promotion_recommend.html", {"form": form, "review": review})


@role_required("manager", "hr", "admin")
def increment_recommend(request, review_id):
    review = get_object_or_404(PerformanceReview, pk=review_id)
    instance = getattr(review, "increment_recommendation", None)
    if request.method == "POST":
        form = IncrementRecommendationForm(request.POST, instance=instance)
        if form.is_valid():
            rec = form.save(commit=False)
            rec.performance_review = review
            rec.recommended_by = _employee(request)
            rec.save()
            review.increment_percentage = rec.recommended_percentage
            review.save(update_fields=["increment_percentage", "updated_at"])
            messages.success(request, "Increment recommendation saved.")
            return redirect("goal_list")
    else:
        form = IncrementRecommendationForm(instance=instance)
    return render(request, "performance/increment_recommend.html", {"form": form, "review": review})


# ---------------------------------------------------------------------------
# Performance Reports (CSV export)
# ---------------------------------------------------------------------------

@role_required("hr", "admin")
def performance_report(request, cycle_id):
    cycle = get_object_or_404(PerformanceCycle, pk=cycle_id)
    reviews = PerformanceReview.objects.filter(performance_cycle=cycle).select_related("employee", "employee__department")

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="performance_report_{cycle.cycle_name}.csv"'
    writer = csv.writer(response)
    writer.writerow([
        "Employee", "Department", "Self Rating", "Manager Rating", "Final Rating",
        "Status", "Promotion Recommended", "Increment %",
    ])
    for r in reviews:
        writer.writerow([
            r.employee.name,
            r.employee.department.name if r.employee.department else "",
            r.self_rating, r.manager_rating, r.final_rating,
            r.get_status_display(), r.promotion_recommended, r.increment_percentage,
        ])
    return response


# ---------------------------------------------------------------------------
# Performance Dashboard
# ---------------------------------------------------------------------------

@login_required
def dashboard(request):
    emp = _employee(request)
    cycles = PerformanceCycle.objects.all()
    active_cycle = cycles.filter(status=PerformanceCycle.Status.ACTIVE).first()

    context = {"active_cycle": active_cycle, "role": emp.role if emp else None}

    if emp and emp.role in ("hr", "admin"):
        reviews = PerformanceReview.objects.filter(performance_cycle=active_cycle) if active_cycle else PerformanceReview.objects.none()
        context.update({
            "total_reviews": reviews.count(),
            "completed_reviews": reviews.filter(status=PerformanceReview.Status.COMPLETED).count(),
            "pending_reviews": reviews.exclude(status=PerformanceReview.Status.COMPLETED).count(),
            "avg_final_rating": reviews.aggregate(avg=Avg("final_rating"))["avg"],
            "by_department": reviews.values("employee__department__name").annotate(
                avg_rating=Avg("final_rating"), count=Count("id")
            ),
            "promotions_pending": PromotionRecommendation.objects.filter(status="pending").count(),
            "increments_pending": IncrementRecommendation.objects.filter(status="pending").count(),
        })
    elif emp and emp.role == "manager":
        team_reviews = PerformanceReview.objects.filter(
            employee__manager=emp, performance_cycle=active_cycle
        ) if active_cycle else PerformanceReview.objects.none()
        context.update({
            "team_reviews": team_reviews,
            "pending_evaluations": team_reviews.filter(status=PerformanceReview.Status.SELF_SUBMITTED).count(),
        })
    else:
        my_review = PerformanceReview.objects.filter(employee=emp, performance_cycle=active_cycle).first() if active_cycle else None
        my_goals = Goal.objects.filter(employee=emp, performance_cycle=active_cycle) if active_cycle else Goal.objects.none()
        context.update({"my_review": my_review, "my_goals": my_goals})

    return render(request, "performance/dashboard.html", context)
