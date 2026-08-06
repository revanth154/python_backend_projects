from rest_framework import status, viewsets, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from .dashboard import RecruitmentDashboard
from django.db.models.deletion import ProtectedError
from rest_framework.views import APIView
from .reports import RecruitmentReportService
from .models import (
    JobPosition,
    Candidate,
    Interview,
    Offer,
)

from .serializers import (
    JobPositionSerializer,
    CandidateSerializer,
    InterviewSerializer,
    OfferSerializer,
)

from .services.recruitment_service import RecruitmentService
from .services.interview_service import InterviewService
from .services.offer_service import OfferService
from .services.onboarding_service import OnboardingService


class JobPositionViewSet(viewsets.ModelViewSet):

    queryset = JobPosition.objects.all()
    serializer_class = JobPositionSerializer

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    filterset_fields = [
        "department",
        "status",
        "employment_type",
    ]

    search_fields = [
        "job_code",
        "title",
        "location",
    ]

    ordering_fields = [
        "created_at",
        "salary_min",
        "salary_max",
    ]

    ordering = ["-created_at"]
    def destroy(self, request, *args, **kwargs):
        instance =self.get_object()
        try:
            instance.delete()
            return Response(status=status.HTTP_204_NO_CONTET)
        except ProtectedError:
            return Response(
                {
                    "error":(
                        "Job position cannot be deleted because " "candidate have already applied"
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

    def perform_create(self, serializer):
        serializer.save()


class CandidateViewSet(viewsets.ModelViewSet):

    queryset = Candidate.objects.select_related(
        "job_position"
    )

    serializer_class = CandidateSerializer

    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]

    filterset_fields = [
        "status",
        "job_position",
    ]

    search_fields = [
        "candidate_id",
        "first_name",
        "last_name",
        "email",
    ]

    ordering = ["-created_at"]

    def perform_create(self, serializer):
        serializer.save()


class InterviewViewSet(viewsets.ModelViewSet):

    queryset = Interview.objects.select_related(
        "candidate",
        "interviewer",
    )

    serializer_class = InterviewSerializer

    ordering = ["scheduled_date"]

    def perform_create(self, serializer):
        serializer.save()

    @action(detail=True, methods=["put"])
    def feedback(self, request, pk=None):

        interview = self.get_object()

        feedback = request.data.get("feedback")

        rating = int(request.data.get("rating"))

        InterviewService.submit_feedback(
            interview,
            feedback,
            rating,
        )

        return Response(
            {
                "message": "Interview feedback submitted successfully."
            }
        )


class OfferViewSet(viewsets.ModelViewSet):

    queryset = Offer.objects.select_related(
        "candidate"
    )

    serializer_class = OfferSerializer

    ordering = ["-offer_date"]

    def perform_create(self, serializer):
        serializer.save()

    @action(detail=True, methods=["put"])
    def accept(self, request, pk=None):

        offer = self.get_object()

        OfferService.accept_offer(offer)

        return Response(
            {
                "message": "Offer accepted successfully."
            }
        )

    @action(detail=True, methods=["put"])
    def reject(self, request, pk=None):

        offer = self.get_object()

        OfferService.reject_offer(offer)

        return Response(
            {
                "message": "Offer rejected successfully."
            }
        )

    @action(detail=True, methods=["post"])
    def onboard(self, request, pk=None):

        offer = self.get_object()

        result = OnboardingService.onboard_employee(
            offer
        )

        return Response(
            {
                "message": "Employee onboarded successfully.",
                "employee_id": result["employee"].employee_id,
            },
            status=status.HTTP_201_CREATED,
        )
class RecruitmentDashboardAPIView(APIView):

    def get(self, request):

        data = RecruitmentDashboard.get_dashboard_data()

        return Response(data)
class JobReportAPIView(APIView):

    def get(self, request):
        return Response(
            RecruitmentReportService.job_report()
        )


class CandidateReportAPIView(APIView):

    def get(self, request):
        return Response(
            RecruitmentReportService.candidate_report()
        )


class InterviewAnalyticsAPIView(APIView):

    def get(self, request):
        return Response(
            RecruitmentReportService.interview_analytics()
        )


class ExportCSVAPIView(APIView):

    def get(self, request):
        return RecruitmentReportService.export_csv()


class ExportExcelAPIView(APIView):

    def get(self, request):
        return RecruitmentReportService.export_excel()


class ExportPDFAPIView(APIView):

    def get(self, request):
        return RecruitmentReportService.export_pdf()