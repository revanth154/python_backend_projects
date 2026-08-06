from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.decorators import api_view

from .services import DashboardService


class DashboardAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(DashboardService.dashboard_data())


@api_view(["GET"])
def dashboard_statistics(request):
    data = DashboardService.dashboard_data()

    return Response({
        "employees": data["total_employees"],
        "departments": data["total_departments"],
        "attendance": data["attendance_today"],
        "pending_leaves": data["pending_leaves"],
    })