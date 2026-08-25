from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import JobOpening, Candidate
from .serializers import ApplicationSerializer, AdvanceStageSerializer
from .queries.recruitment_queries import ApplicationQuery, JobOpeningQuery
from .services.recruitment_service import RecruitmentService


class ApplicationViewSet(viewsets.ViewSet):

    def list(self, request):
        pipeline = ApplicationQuery.pipeline_for_opening(request.query_params["job_opening"])
        return Response(ApplicationSerializer(pipeline, many=True).data)

    def create(self, request):
        job_opening = JobOpeningQuery.get_by_id(request.data["job_opening_id"])
        candidate = Candidate.objects.get(id=request.data["candidate_id"])
        application = RecruitmentService(actor=request.user).submit_application(
            job_opening=job_opening, candidate=candidate
        )
        return Response(ApplicationSerializer(application).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="advance-stage")
    def advance_stage(self, request, pk=None):
        application = ApplicationQuery.get_by_id(pk)
        serializer = AdvanceStageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        updated = RecruitmentService(actor=request.user).advance_stage(
            application, serializer.validated_data["target_stage"]
        )
        return Response(ApplicationSerializer(updated).data)
