from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from core.response import success_response, error_response
from .models import User
from .serializers import (
    UserSerializer, RegisterSerializer, ChangePasswordSerializer, HRMSTokenObtainPairSerializer
)


class HRMSTokenObtainPairView(TokenObtainPairView):
    serializer_class = HRMSTokenObtainPairSerializer


class RegisterView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return success_response(UserSerializer(user).data, message="User registered", status_code=201)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return success_response(UserSerializer(request.user).data)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        if not user.check_password(serializer.validated_data["old_password"]):
            return error_response("Old password is incorrect", status_code=400)
        user.set_password(serializer.validated_data["new_password"])
        user.save()
        return success_response(message="Password changed successfully")
