"""
performance/views.py

Views contain ONLY request validation (via serializers/permissions) and
calls into the service layer - no business logic here.
"""
from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from rest_framework import permissions as drf_permissions
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from . import services
from .models import Goal, PerformanceCycle, PerformanceReview
from .permissions import (
    IsGoalOwnerManagerOrHR,
    IsHRUser,
    IsSelfOrManagerOrHR,
    get_employee,
    is_hr,
    is_manager_of,
)
from .serializers import (
    GoalSerializer,
    HRReviewSerializer,
    ManagerReviewSerializer,
    PerformanceCycleSerializer,
    PerformanceReviewSerializer,
    SelfReviewSubmitSerializer,
)


def _as_drf_validation_error(exc: DjangoValidationError):
    from rest_framework.exceptions import ValidationError as DRFValidationError

    return DRFValidationError(exc.messages if hasattr(exc, "messages") else str(exc))


class PerformanceCycleViewSet(viewsets.ModelViewSet):
    """
    POST   /api/v1/performance/cycles/
    GET    /api/v1/performance/cycles/
    PUT    /api/v1/performance/cycles/{id}/
    DELETE /api/v1/performance/cycles/{id}/
    """
    queryset = PerformanceCycle.objects.all()
    serializer_class = PerformanceCycleSerializer
    permission_classes = [IsHRUser]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            cycle = services.create_cycle(**serializer.validated_data)
        except DjangoValidationError as exc:
            raise _as_drf_validation_error(exc)
        return Response(
            self.get_serializer(cycle).data, status=status.HTTP_201_CREATED
        )


class GoalViewSet(viewsets.ModelViewSet):
    """
    POST   /api/v1/performance/goals/
    GET    /api/v1/performance/goals/
    PUT    /api/v1/performance/goals/{id}/
    DELETE /api/v1/performance/goals/{id}/
    """
    serializer_class = GoalSerializer
    permission_classes = [drf_permissions.IsAuthenticated, IsGoalOwnerManagerOrHR]

    def get_queryset(self):
        request = self.request
        qs = Goal.objects.all()
        if is_hr(request):
            return qs
        employee = get_employee(request)
        if employee is None:
            return qs.none()
        # Own goals + direct reports' goals
        return qs.filter(employee=employee) | qs.filter(employee__manager_id=employee.id)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            goal = services.assign_goal(
                employee=serializer.validated_data["employee"],
                performance_cycle=serializer.validated_data["performance_cycle"],
                title=serializer.validated_data["title"],
                goal_type=serializer.validated_data["goal_type"],
                weightage=serializer.validated_data["weightage"],
                description=serializer.validated_data.get("description", ""),
                target_value=serializer.validated_data.get("target_value"),
                status=serializer.validated_data.get("status"),
            )
        except DjangoValidationError as exc:
            raise _as_drf_validation_error(exc)
        return Response(self.get_serializer(goal).data, status=status.HTTP_201_CREATED)


class PerformanceReviewViewSet(viewsets.GenericViewSet):
    """
    POST /api/v1/performance/reviews/self/
    PUT  /api/v1/performance/reviews/{id}/manager/
    PUT  /api/v1/performance/reviews/{id}/hr/
    GET  /api/v1/performance/reviews/
    """
    serializer_class = PerformanceReviewSerializer
    permission_classes = [drf_permissions.IsAuthenticated, IsSelfOrManagerOrHR]

    def get_queryset(self):
        request = self.request
        qs = PerformanceReview.objects.all()
        if is_hr(request):
            return qs
        employee = get_employee(request)
        if employee is None:
            return qs.none()
        return qs.filter(employee=employee) | qs.filter(employee__manager_id=employee.id)

    def list(self, request):
        page = self.paginate_queryset(self.get_queryset())
        serializer = self.get_serializer(page or self.get_queryset(), many=True)
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)

    @action(detail=False, methods=["post"], url_path="self")
    def submit_self(self, request):
        employee = get_employee(request)
        if employee is None:
            return Response(
                {"detail": "No employee profile linked to this user."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = SelfReviewSubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            review = services.submit_self_review(
                employee=employee,
                performance_cycle=serializer.validated_data["performance_cycle"],
                self_rating=serializer.validated_data["self_rating"],
                self_comments=serializer.validated_data.get("self_comments", ""),
            )
        except DjangoValidationError as exc:
            raise _as_drf_validation_error(exc)
        return Response(
            PerformanceReviewSerializer(review).data, status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=["put"], url_path="manager")
    def update_manager(self, request, pk=None):
        review = get_object_or_404(PerformanceReview, pk=pk)
        manager = get_employee(request)
        if not (is_hr(request) or is_manager_of(request, review.employee)):
            return Response(
                {"detail": "Managers may only review their direct team."},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = ManagerReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            review = services.manager_review(
                review=review,
                manager=manager,
                manager_rating=serializer.validated_data["manager_rating"],
                manager_comments=serializer.validated_data.get("manager_comments", ""),
            )
        except DjangoValidationError as exc:
            raise _as_drf_validation_error(exc)
        return Response(PerformanceReviewSerializer(review).data)

    @action(detail=True, methods=["put"], url_path="hr", permission_classes=[IsHRUser])
    def update_hr(self, request, pk=None):
        review = get_object_or_404(PerformanceReview, pk=pk)
        serializer = HRReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            review = services.hr_review(
                review=review,
                hr_comments=serializer.validated_data.get("hr_comments", ""),
                increment_percentage=serializer.validated_data.get("increment_percentage"),
                promotion_recommended=serializer.validated_data.get("promotion_recommended"),
                finalize=serializer.validated_data.get("finalize", True),
            )
        except DjangoValidationError as exc:
            raise _as_drf_validation_error(exc)
        return Response(PerformanceReviewSerializer(review).data)
