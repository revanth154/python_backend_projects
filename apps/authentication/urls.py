from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import HRMSTokenObtainPairView, RegisterView, MeView, ChangePasswordView

urlpatterns = [
    path("register/", RegisterView.as_view(), name="auth-register"),
    path("login/", HRMSTokenObtainPairView.as_view(), name="auth-login"),
    path("refresh/", TokenRefreshView.as_view(), name="auth-refresh"),
    path("me/", MeView.as_view(), name="auth-me"),
    path("change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
]
