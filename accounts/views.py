from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_cookie
from django.contrib.sites.shortcuts import get_current_site
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.core.mail import send_mail
from django.contrib.auth.tokens import default_token_generator
from django.db.models import Count, Avg, Sum
from django.contrib.auth.views import (
    PasswordResetView, PasswordResetDoneView, 
    PasswordResetConfirmView, PasswordResetCompleteView, 
    PasswordChangeView
)
from django.urls import reverse_lazy
from datetime import date

from .models import User
from .forms import UserRegistrationForm, UserLoginForm, UserProfileForm
from employees.models import Employee
from departments.models import Department
from services.dashboard_service import DashboardService

def register_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
        
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            # DEV MODE: Activate user immediately (no email verification required)
            user = form.save(commit=False)
            user.is_active = True
            user.set_password(form.cleaned_data['password'])
            user.save()
            
            # 1. Sync or Create corresponding Employee record
            default_dept = Department.objects.first()
            if not default_dept:
                default_dept = Department.objects.create(
                    name="General", 
                    description="General Department"
                )
                
            employee, created = Employee.objects.get_or_create(
                employee_id=user.employee_id,
                defaults={
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'email': user.email,
                    'phone': user.phone or '',
                    'salary': 10000.00,
                    'joining_date': date.today(),
                    'designation': user.role,
                    'department': default_dept,
                    'status': 'active',  # Sync with user is_active status
                    'profile_image': user.profile_image
                }
            )
            if not created:
                employee.first_name = user.first_name
                employee.last_name = user.last_name
                employee.email = user.email
                employee.phone = user.phone or employee.phone
                if user.profile_image:
                    employee.profile_image = user.profile_image
                employee.status = 'active'
                employee.save()

            # DEV MODE: Log user in directly after registration
            login(request, user)
            setup_user_session(request, user)
            messages.success(request, f"Welcome, {user.first_name or user.email}! Your account has been created and activated.")
            return redirect('accounts:dashboard')
    else:
        form = UserRegistrationForm()
        
    return render(request, 'accounts/register.html', {'form': form})


def verify_email_view(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None:
        if user.is_active:
            messages.info(request, "Your email is already verified. Please log in.")
            return redirect('accounts:login')

        if default_token_generator.check_token(user, token):
            user.is_active = True
            user.save()
            
            # Sync Employee record status
            employee = Employee.objects.filter(employee_id=user.employee_id).first()
            if employee:
                employee.status = 'active'
                employee.save()
                
            login(request, user)
            setup_user_session(request, user)
            messages.success(request, "Your account has been successfully verified and logged in!")
            return redirect('accounts:dashboard')

    return render(request, 'accounts/verify_email_invalid.html')


def setup_user_session(request, user):
    """
    Sets up session metadata for the logged-in user to prevent N+1 session queries
    and secure against session fixation.
    """
    request.session.cycle_key()
    request.session['user_email'] = user.email
    request.session['user_role'] = user.role
    request.session['dashboard_preferences'] = {'theme': 'dark', 'refresh_rate': 60}
    
    # Store user's department ID in session if they have an Employee profile
    if user.employee_id:
        employee = Employee.objects.filter(employee_id=user.employee_id).first()
        if employee and employee.department:
            request.session['selected_department_id'] = employee.department.id
        else:
            request.session['selected_department_id'] = None
    else:
        request.session['selected_department_id'] = None


def login_view(request):
    if request.user.is_authenticated:
        return redirect('accounts:dashboard')
        
    if request.method == 'POST':
        form = UserLoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            user = authenticate(request, email=email, password=password)
            
            if user is not None:
                if user.is_active:
                    login(request, user)
                    setup_user_session(request, user)
                    messages.success(request, f"Welcome back, {user.first_name or user.email}!")  # type: ignore
                    next_url = request.GET.get('next', '')
                    if next_url:
                        return redirect(next_url)
                    return redirect('accounts:dashboard')
                else:
                    messages.warning(request, "Your account is not active. Please complete email verification.")
                    return redirect('accounts:login')
            else:
                messages.error(request, "Invalid email or password.")
    else:
        form = UserLoginForm()
        
    return render(request, 'accounts/login.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    request.session.flush()
    messages.info(request, "You have been logged out.")
    return redirect('accounts:login')


@login_required
@cache_page(120)
@vary_on_cookie
def dashboard_view(request):
    role = request.user.role
    context = {'role': role}
    
    if role in ['ADMIN', 'HR', 'MANAGER'] or request.user.is_superuser:
        stats = DashboardService.get_admin_dashboard_data()
        context.update(stats)
    else:  # EMPLOYEE
        employee = DashboardService.get_employee_dashboard_data(request.user)
        context['employee'] = employee
        
    return render(request, 'accounts/dashboard.html', context)


@login_required
def profile_view(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            
            # Sync details to Employee record
            employee = Employee.objects.filter(employee_id=request.user.employee_id).first()
            if employee:
                employee.first_name = request.user.first_name
                employee.last_name = request.user.last_name
                employee.phone = request.user.phone or employee.phone
                if request.user.profile_image:
                    employee.profile_image = request.user.profile_image
                employee.save()
                
            messages.success(request, "Your profile has been updated successfully!")
            return redirect('accounts:profile')
    else:
        form = UserProfileForm(instance=request.user)
        
    return render(request, 'accounts/profile.html', {'form': form})


# Password management CBVs
class CustomPasswordChangeView(PasswordChangeView):
    template_name = 'accounts/change_password.html'
    success_url = reverse_lazy('accounts:dashboard')
    
    def form_valid(self, form):
        messages.success(self.request, "Your password has been changed successfully!")
        return super().form_valid(form)


class CustomPasswordResetView(PasswordResetView):
    template_name = 'accounts/password_reset_form.html'
    email_template_name = 'accounts/password_reset_email.html'
    subject_template_name = 'accounts/password_reset_subject.txt'
    success_url = reverse_lazy('accounts:password_reset_done')


class CustomPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'accounts/password_reset_done.html'


class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'accounts/password_reset_confirm.html'
    success_url = reverse_lazy('accounts:password_reset_complete')


class CustomPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = 'accounts/password_reset_complete.html'


# ================= REST API VIEWS & THROTTLES =================

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from rest_framework.throttling import SimpleRateThrottle
from rest_framework_simplejwt.tokens import RefreshToken
from api.responses import SuccessResponse
from django.core.mail import send_mail
from django.contrib.auth.signals import user_logged_in, user_logged_out

from .security import log_security_event, get_client_ip
from .serializers import (
    APILoginSerializer,
    APIChangePasswordSerializer,
    APIForgotPasswordSerializer,
    APIResetPasswordSerializer,
    UserProfileSerializer
)
from .services import (
    blacklist_user_tokens,
    generate_forgot_password_token,
    verify_and_consume_reset_token
)
from .permissions import IsSelfOrAdminOrHR


class LoginThrottle(SimpleRateThrottle):
    scope = 'login'
    def get_cache_key(self, request, view):
        if request.user and request.user.is_authenticated:
            ident = request.user.pk
        else:
            ident = self.get_ident(request)
        return self.cache_format % {'scope': self.scope, 'ident': ident}


class EmployeeThrottle(SimpleRateThrottle):
    scope = 'employee'
    def get_cache_key(self, request, view):
        if request.user and request.user.is_authenticated:
            ident = request.user.pk
        else:
            ident = self.get_ident(request)
        return self.cache_format % {'scope': self.scope, 'ident': ident}


class ReportThrottle(SimpleRateThrottle):
    scope = 'report'
    def get_cache_key(self, request, view):
        if request.user and request.user.is_authenticated:
            ident = request.user.pk
        else:
            ident = self.get_ident(request)
        return self.cache_format % {'scope': self.scope, 'ident': ident}


class APILoginView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [LoginThrottle]

    def post(self, request):
        serializer = APILoginSerializer(data=request.data)
        ip = get_client_ip(request)
        
        if not serializer.is_valid():
            log_security_event(None, ip, "Login Failure", "Failure", "Invalid payload format.")
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data['email']
        password = serializer.validated_data['password']
        
        user = authenticate(request, username=email, password=password)
        if user is None:
            # Check if user exists to log correctly
            matching_user = User.objects.filter(email__iexact=email).first()
            log_security_event(
                user=matching_user,
                ip_address=ip,
                action="Login Failure",
                status="Failure",
                details="Invalid credentials provided."
            )
            return Response({"success": False, "message": "Invalid email or password."}, status=status.HTTP_401_UNAUTHORIZED)

        if not user.is_active:
            log_security_event(
                user=user,
                ip_address=ip,
                action="Login Failure",
                status="Failure",
                details="User account is inactive."
            )
            return Response({"success": False, "message": "User account is inactive."}, status=status.HTTP_403_FORBIDDEN)

        # Success path
        refresh = RefreshToken.for_user(user)
        user_logged_in.send(sender=user.__class__, request=request, user=user)
        log_security_event(
            user=user,
            ip_address=ip,
            action="Login Success",
            status="Success",
            details="User logged in successfully via JWT."
        )
        
        data = {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "user": UserProfileSerializer(user).data
        }
        return SuccessResponse(data=data, message="Login successful.")


class APIRefreshTokenView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [LoginThrottle]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        ip = get_client_ip(request)
        if not refresh_token:
            log_security_event(None, ip, "Token Refresh Failure", "Failure", "Refresh token not provided.")
            return Response({"success": False, "message": "Refresh token is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            refresh = RefreshToken(refresh_token)
            data = {
                "access": str(refresh.access_token)
            }
            return SuccessResponse(data=data, message="Token refreshed successfully.")
        except Exception as e:
            log_security_event(None, ip, "Token Refresh Failure", "Failure", f"Exception: {str(e)}")
            return Response({"success": False, "message": "Invalid or blacklisted refresh token."}, status=status.HTTP_401_UNAUTHORIZED)


class APILogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        ip = get_client_ip(request)
        if not refresh_token:
            log_security_event(request.user, ip, "Token Blacklist Failure", "Failure", "Logout attempt without refresh token.")
            return Response({"success": False, "message": "Refresh token is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            token = RefreshToken(refresh_token)
            token.blacklist()
            user_logged_out.send(sender=request.user.__class__, request=request, user=request.user)
            log_security_event(
                user=request.user,
                ip_address=ip,
                action="Token Blacklisted",
                status="Success",
                details="Refresh token blacklisted successfully during logout."
            )
            return SuccessResponse(message="Logged out successfully.")
        except Exception as e:
            log_security_event(
                user=request.user,
                ip_address=ip,
                action="Token Blacklist Failure",
                status="Failure",
                details=f"Logout blacklist failed: {str(e)}"
            )
            return Response({"success": False, "message": "Invalid or expired token."}, status=status.HTTP_400_BAD_REQUEST)


class APIChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = APIChangePasswordSerializer(data=request.data, context={'request': request})
        ip = get_client_ip(request)
        if not serializer.is_valid():
            log_security_event(request.user, ip, "Password Change", "Failure", "Validation failed for changing password.")
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        user = request.user
        user.set_password(serializer.validated_data['new_password'])
        user.save()
        
        # Revoke outstanding tokens
        blacklist_user_tokens(user)
        
        log_security_event(
            user=user,
            ip_address=ip,
            action="Password Change",
            status="Success",
            details="Password changed successfully, all outstanding sessions revoked."
        )
        return SuccessResponse(message="Password changed successfully. Please log in again.")


class APIForgotPasswordView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [LoginThrottle]

    def post(self, request):
        serializer = APIForgotPasswordSerializer(data=request.data)
        ip = get_client_ip(request)
        if not serializer.is_valid():
            log_security_event(None, ip, "Password Reset Request", "Failure", "ForgotPassword validation failed.")
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data['email']
        user = User.objects.get(email__iexact=email)
        
        token = generate_forgot_password_token(user)
        
        # Send Reset Token via Email
        subject = "HRMS Password Reset Code"
        message = f"Hello {user.first_name or user.email},\n\nYou requested a password reset. Use the following code to reset your password:\n\n{token}\n\nThis code will expire in 15 minutes."
        
        try:
            send_mail(
                subject,
                message,
                'security@company.local',
                [user.email],
                fail_silently=False
            )
            log_security_event(
                user=user,
                ip_address=ip,
                action="Password Reset Request",
                status="Success",
                details="Secure password reset token generated and sent to user email."
            )
            return SuccessResponse(message="Password reset code sent to your email.")
        except Exception as e:
            log_security_event(
                user=user,
                ip_address=ip,
                action="Password Reset Request",
                status="Failure",
                details=f"Failed to send email: {str(e)}"
            )
            return Response({"success": False, "message": "Failed to send reset code email."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class APIResetPasswordView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [LoginThrottle]

    def post(self, request):
        serializer = APIResetPasswordSerializer(data=request.data)
        ip = get_client_ip(request)
        if not serializer.is_valid():
            log_security_event(None, ip, "Password Reset", "Failure", "ResetPassword validation failed.")
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        token = serializer.validated_data['token']
        new_password = serializer.validated_data['new_password']
        
        user = verify_and_consume_reset_token(token)
        if not user:
            log_security_event(None, ip, "Password Reset", "Failure", "Invalid or expired password reset token.")
            return Response({"success": False, "message": "Invalid or expired reset token."}, status=status.HTTP_400_BAD_REQUEST)

        user.set_password(new_password)
        user.save()
        
        # Revoke outstanding tokens
        blacklist_user_tokens(user)
        
        log_security_event(
            user=user,
            ip_address=ip,
            action="Password Reset",
            status="Success",
            details="Password reset successful using secure token."
        )
        return SuccessResponse(message="Password reset successful. You can now log in with your new password.")


class ProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSelfOrAdminOrHR]
    throttle_classes = [EmployeeThrottle]

    def get(self, request):
        serializer = UserProfileSerializer(request.user)
        return SuccessResponse(data=serializer.data, message="User profile retrieved successfully.")

    def put(self, request):
        serializer = UserProfileSerializer(request.user, data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        serializer.save()
        
        # Sync changes to Employee record
        employee = Employee.objects.filter(employee_id=request.user.employee_id).first()
        if employee:
            employee.first_name = request.user.first_name
            employee.last_name = request.user.last_name
            employee.phone = request.user.phone or employee.phone
            if request.user.profile_image:
                employee.profile_image = request.user.profile_image
            employee.save()

        return SuccessResponse(data=serializer.data, message="Profile updated successfully.")
