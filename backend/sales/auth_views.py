from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.conf import settings
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import UserProfile, Role, PasswordResetToken
from .serializers import UserRegistrationSerializer
from .notification_views import notify_admins_of_user_registration
from .permissions import CanManageRoles, IsManagerOrAdminRole, IsManagerRole
from .email_utils import send_welcome_email, send_password_reset_email
import logging
import secrets
from datetime import timedelta

# Configure logger
logger = logging.getLogger(__name__)

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)

        # Add custom claims
        token['username'] = user.username
        token['email'] = user.email
        token['first_name'] = user.first_name
        token['last_name'] = user.last_name
        token['is_staff'] = user.is_staff
        token['is_superuser'] = user.is_superuser

        # Add role information
        try:
            profile = user.profile
            if profile.role:
                token['role'] = profile.role.name
                token['role_display_name'] = profile.role.display_name
                token['role_id'] = profile.role.id
            else:
                token['role'] = None
                token['role_display_name'] = 'No Role'
                token['role_id'] = None
        except UserProfile.DoesNotExist:
            token['role'] = None
            token['role_display_name'] = 'No Role'
            token['role_id'] = None

        return token

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

@api_view(['POST'])
@permission_classes([AllowAny])
def register(request):
    """
    Register a new user with optional role assignment
    """
    try:
        data = request.data

        # Validate required fields
        required_fields = ['username', 'email', 'password', 'first_name', 'last_name']
        for field in required_fields:
            if not data.get(field):
                return Response({
                    'error': f'{field} is required'
                }, status=status.HTTP_400_BAD_REQUEST)

        # Check if username already exists
        if User.objects.filter(username=data['username']).exists():
            return Response({
                'error': 'Username already exists'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Check if email already exists
        if User.objects.filter(email=data['email']).exists():
            return Response({
                'error': 'Email already exists'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Validate password
        try:
            validate_password(data['password'])
        except ValidationError as e:
            return Response({
                'error': list(e.messages)
            }, status=status.HTTP_400_BAD_REQUEST)

        # Create user
        user = User.objects.create_user(
            username=data['username'],
            email=data['email'],
            password=data['password'],
            first_name=data['first_name'],
            last_name=data['last_name']
        )

        # Create user profile and assign manager role to all public registrations
        profile = UserProfile.objects.create(user=user)
        role_info = None

        # Force assign 'manager' role to all new public registrations
        assigned_role = None
        try:
            assigned_role = Role.objects.get(name='manager')
            logger.info(f"Public registration: User {user.username} assigned 'manager' role")
        except Role.DoesNotExist:
            # Create manager role if it doesn't exist
            logger.error("Manager role not found. Creating manager role.")
            try:
                assigned_role = Role.objects.create(
                    name='manager',
                    display_name='Manager',
                    description='Manager role with full access to sales operations and user management'
                )
                logger.info(f"Created 'manager' role and assigned to user {user.username}")
            except Exception as e:
                logger.error(f"Failed to create manager role for user {user.username}: {str(e)}")

        # Assign the role to the profile
        if assigned_role:
            profile.role = assigned_role
            profile.save()
            role_info = {
                'id': assigned_role.id,
                'name': assigned_role.name,
                'display_name': assigned_role.display_name
            }
            logger.info(f"Successfully assigned role '{assigned_role.name}' to user {user.username}")
        else:
            logger.warning(f"No role assigned to user {user.username} - user will have limited access")

        # Generate tokens
        refresh = RefreshToken.for_user(user)

        # Notify admins of new user registration
        notify_admins_of_user_registration(user)

        return Response({
            'success': True,
            'message': 'User registered successfully with manager role',
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'role': role_info
            },
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return Response({
            'error': 'Registration failed',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    """
    Login user and return JWT tokens
    """
    try:
        username = request.data.get('username')
        password = request.data.get('password')
        
        if not username or not password:
            return Response({
                'error': 'Username and password are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Authenticate user
        user = authenticate(username=username, password=password)
        
        if user is None:
            return Response({
                'error': 'Invalid credentials'
            }, status=status.HTTP_401_UNAUTHORIZED)
        
        if not user.is_active:
            return Response({
                'error': 'Account is disabled'
            }, status=status.HTTP_401_UNAUTHORIZED)

        # Update last_login timestamp manually
        user.last_login = timezone.now()
        user.save(update_fields=['last_login'])
        logger.info(f"Updated last_login for user {user.username} to {user.last_login}")

        # Generate tokens
        refresh = RefreshToken.for_user(user)

        # Get role information and assign default role if needed
        role_info = None
        try:
            profile = user.profile

            # If user has no role, assign default 'salesperson' role
            if not profile.role:
                try:
                    default_role = Role.objects.get(name='salesperson')
                    profile.role = default_role
                    profile.save()
                    logger.info(f"Assigned default 'salesperson' role to existing user {user.username} during login")
                except Role.DoesNotExist:
                    logger.warning(f"Default 'salesperson' role not found for existing user {user.username}")

            if profile.role:
                role_info = {
                    'id': profile.role.id,
                    'name': profile.role.name,
                    'display_name': profile.role.display_name
                }
        except UserProfile.DoesNotExist:
            # Create profile if it doesn't exist and assign default role
            try:
                default_role = Role.objects.get(name='salesperson')
                profile = UserProfile.objects.create(user=user, role=default_role)
                role_info = {
                    'id': default_role.id,
                    'name': default_role.name,
                    'display_name': default_role.display_name
                }
                logger.info(f"Created profile with default 'salesperson' role for existing user {user.username}")
            except Role.DoesNotExist:
                # Create profile without role if default role doesn't exist
                UserProfile.objects.create(user=user)
                logger.warning(f"Created profile without role for user {user.username} - default role not found")

        return Response({
            'success': True,
            'message': 'Login successful',
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'is_staff': user.is_staff,
                'is_superuser': user.is_superuser,
                'role': role_info
            },
            'access': str(refresh.access_token),
            'refresh': str(refresh),
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            'error': 'Login failed',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
def logout(request):
    """
    Logout user by blacklisting the refresh token
    """
    try:
        refresh_token = request.data.get('refresh_token')
        
        if not refresh_token:
            return Response({
                'error': 'Refresh token is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        token = RefreshToken(refresh_token)
        token.blacklist()
        
        return Response({
            'success': True,
            'message': 'Logout successful'
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            'error': 'Logout failed',
            'details': str(e)
        }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def user_profile(request):
    """
    Get or update current user profile with role information
    """
    try:
        user = request.user

        # Get or create user profile
        profile, created = UserProfile.objects.get_or_create(user=user)

        if request.method == 'GET':
            # Get role information
            role_info = None
            if profile.role:
                role_info = {
                    'id': profile.role.id,
                    'name': profile.role.name,
                    'display_name': profile.role.display_name,
                    'description': profile.role.description
                }

            return Response({
                'success': True,
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'is_staff': user.is_staff,
                    'is_superuser': user.is_superuser,
                    'date_joined': user.date_joined,
                    'last_login': user.last_login,
                },
                'profile': {
                    'id': profile.id,
                    'phone': profile.phone,
                    'department': profile.department,
                    'hire_date': profile.hire_date,
                    'is_active': profile.is_active,
                    'role': role_info,
                    'permissions': [
                        {
                            'id': perm.id,
                            'name': perm.name,
                            'codename': perm.codename,
                            'content_type': perm.content_type.model
                        } for perm in profile.get_permissions()
                    ] if profile.role else []
                }
            }, status=status.HTTP_200_OK)

        elif request.method == 'PUT':
            # Update user profile
            data = request.data

            # Update User model fields
            user_fields = ['username', 'email', 'first_name', 'last_name']
            user_updated = False

            for field in user_fields:
                if field in data and data[field] is not None:
                    # Check if username or email already exists for other users
                    if field == 'username' and data[field] != user.username:
                        if User.objects.filter(username=data[field]).exclude(id=user.id).exists():
                            return Response({
                                'success': False,
                                'error': 'Username already exists'
                            }, status=status.HTTP_400_BAD_REQUEST)

                    if field == 'email' and data[field] != user.email:
                        if User.objects.filter(email=data[field]).exclude(id=user.id).exists():
                            return Response({
                                'success': False,
                                'error': 'Email already exists'
                            }, status=status.HTTP_400_BAD_REQUEST)

                    setattr(user, field, data[field])
                    user_updated = True

            if user_updated:
                user.save()

            # Update UserProfile model fields
            profile_fields = ['phone', 'department']
            profile_updated = False

            for field in profile_fields:
                if field in data and data[field] is not None:
                    setattr(profile, field, data[field])
                    profile_updated = True

            if profile_updated:
                profile.save()

            # Get updated role information
            role_info = None
            if profile.role:
                role_info = {
                    'id': profile.role.id,
                    'name': profile.role.name,
                    'display_name': profile.role.display_name,
                    'description': profile.role.description
                }

            return Response({
                'success': True,
                'message': 'Profile updated successfully',
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'is_staff': user.is_staff,
                    'is_superuser': user.is_superuser,
                    'date_joined': user.date_joined,
                    'last_login': user.last_login,
                },
                'profile': {
                    'id': profile.id,
                    'phone': profile.phone,
                    'department': profile.department,
                    'hire_date': profile.hire_date,
                    'is_active': profile.is_active,
                    'role': role_info,
                    'permissions': [
                        {
                            'id': perm.id,
                            'name': perm.name,
                            'codename': perm.codename,
                            'content_type': perm.content_type.model
                        } for perm in profile.get_permissions()
                    ] if profile.role else []
                }
            }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            'error': 'Failed to get user profile',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def change_password(request):
    """
    Change user password with proper security validation
    """
    try:
        user = request.user
        data = request.data

        # Validate required fields
        required_fields = ['current_password', 'new_password', 'confirm_password']
        for field in required_fields:
            if not data.get(field):
                return Response({
                    'error': f'{field} is required'
                }, status=status.HTTP_400_BAD_REQUEST)

        current_password = data['current_password']
        new_password = data['new_password']
        confirm_password = data['confirm_password']

        # Verify current password
        if not user.check_password(current_password):
            return Response({
                'error': 'Current password is incorrect'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Check if new password matches confirmation
        if new_password != confirm_password:
            return Response({
                'error': 'New password and confirmation do not match'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Check if new password is different from current password
        if user.check_password(new_password):
            return Response({
                'error': 'New password must be different from current password'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Validate new password using Django's password validation
        try:
            validate_password(new_password, user)
        except ValidationError as e:
            return Response({
                'error': 'Password validation failed',
                'details': list(e.messages)
            }, status=status.HTTP_400_BAD_REQUEST)

        # Update password
        user.set_password(new_password)
        user.save()

        # Log the password change
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"Password changed successfully for user: {user.username}")

        return Response({
            'success': True,
            'message': 'Password changed successfully'
        }, status=status.HTTP_200_OK)

    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Password change failed for user {request.user.username}: {str(e)}")

        return Response({
            'error': 'Password change failed',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsManagerRole])
def create_user(request):
    """
    Create a new user with specific role (admin or salesperson only)
    Only managers can create users (admins are restricted)
    """
    try:
        data = request.data
        current_user = request.user

        # Validate required fields
        required_fields = ['username', 'email', 'password', 'first_name', 'last_name', 'role_id']
        for field in required_fields:
            if not data.get(field):
                return Response({
                    'error': f'{field} is required'
                }, status=status.HTTP_400_BAD_REQUEST)

        # Check if username already exists
        if User.objects.filter(username=data['username']).exists():
            return Response({
                'error': 'Username already exists'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Check if email already exists
        if User.objects.filter(email=data['email']).exists():
            return Response({
                'error': 'Email already exists'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Validate password
        try:
            validate_password(data['password'])
        except ValidationError as e:
            return Response({
                'error': list(e.messages)
            }, status=status.HTTP_400_BAD_REQUEST)

        # Get the role to assign
        try:
            role = Role.objects.get(id=data['role_id'])
        except Role.DoesNotExist:
            return Response({
                'error': 'Invalid role specified'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Validate role assignment permissions
        current_user_role = current_user.profile.role.name if hasattr(current_user, 'profile') and current_user.profile.role else None

        # Only allow creation of admin or salesperson roles
        if role.name not in ['admin', 'salesperson']:
            return Response({
                'error': 'Can only create admin or salesperson users through this endpoint'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Only managers can create admin and salesperson users

        # Create user
        user = User.objects.create_user(
            username=data['username'],
            email=data['email'],
            password=data['password'],
            first_name=data['first_name'],
            last_name=data['last_name']
        )

        # Create user profile and assign role
        profile = UserProfile.objects.create(user=user, role=role)

        logger.info(f"User {user.username} created by {current_user.username} with role {role.name}")

        # Send welcome email with credentials
        email_sent = False
        email_error = None

        try:
            email_sent = send_welcome_email(
                user=user,
                password=data['password'],  # Send the original password
                created_by=current_user,
                role=role
            )
            logger.info(f"Welcome email sent successfully to {user.email}")
        except Exception as e:
            email_error = str(e)
            logger.error(f"Failed to send welcome email to {user.email}: {email_error}")
            # Continue with user creation even if email fails

        # Prepare role info for response
        role_info = {
            'id': role.id,
            'name': role.name,
            'display_name': role.display_name
        }

        # Prepare response message based on email status
        if email_sent:
            message = f'User created successfully with {role.display_name} role. Welcome email sent to {user.email}.'
        else:
            message = f'User created successfully with {role.display_name} role. Warning: Welcome email could not be sent to {user.email}.'

        response_data = {
            'success': True,
            'message': message,
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'role': role_info
            },
            'email_sent': email_sent
        }

        # Include email error details if email failed
        if email_error:
            response_data['email_error'] = email_error

        return Response(response_data, status=status.HTTP_201_CREATED)

    except Exception as e:
        logger.error(f"Error creating user: {str(e)}")
        return Response({
            'error': 'User creation failed',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def test_update_last_login(request):
    """
    Test endpoint to manually update last_login for debugging
    Only for development/testing purposes
    """
    try:
        user = request.user
        user.last_login = timezone.now()
        user.save()

        logger.info(f"Manually updated last_login for user {user.username} to {user.last_login}")

        return Response({
            'success': True,
            'message': f'Updated last_login for {user.username}',
            'last_login': user.last_login.isoformat()
        }, status=status.HTTP_200_OK)

    except Exception as e:
        logger.error(f"Failed to update last_login for user {request.user.username}: {str(e)}")
        return Response({
            'error': 'Failed to update last_login',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def debug_user_login_info(request):
    """
    Debug endpoint to check current user's login information
    """
    try:
        user = request.user

        return Response({
            'user_info': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'is_active': user.is_active,
                'date_joined': user.date_joined.isoformat() if user.date_joined else None,
                'last_login': user.last_login.isoformat() if user.last_login else None,
                'last_login_raw': str(user.last_login),
            },
            'timezone_info': {
                'current_timezone': str(timezone.get_current_timezone()),
                'current_time': timezone.now().isoformat(),
            }
        }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            'error': 'Failed to get user debug info',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def request_password_reset(request):
    """
    Request password reset - generates secure token and sends email
    """
    try:
        email = request.data.get('email', '').strip().lower()

        if not email:
            return Response({
                'error': 'Email address is required'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Check if user exists - handle multiple users with same email
        try:
            # Get the first active user with this email (in case of duplicates)
            user = User.objects.filter(email=email, is_active=True).first()

            if not user:
                # For security, don't reveal if email exists or not
                # Always return success to prevent email enumeration
                return Response({
                    'success': True,
                    'message': 'If an account with this email exists, you will receive a password reset link shortly.'
                }, status=status.HTTP_200_OK)

        except Exception as e:
            logger.error(f"Error querying user with email {email}: {str(e)}")
            # For security, don't reveal database errors
            return Response({
                'success': True,
                'message': 'If an account with this email exists, you will receive a password reset link shortly.'
            }, status=status.HTTP_200_OK)

        # Rate limiting: Check if user has requested reset recently
        recent_tokens = PasswordResetToken.objects.filter(
            user=user,
            created_at__gte=timezone.now() - timedelta(hours=1)
        ).count()

        if recent_tokens >= 3:
            return Response({
                'error': 'Too many password reset requests. Please wait before requesting again.'
            }, status=status.HTTP_429_TOO_MANY_REQUESTS)

        # Generate secure token
        token = secrets.token_urlsafe(32)

        # Create password reset token record
        reset_token = PasswordResetToken.objects.create(
            user=user,
            token=token,
            expires_at=timezone.now() + timedelta(hours=24)
        )

        # Build reset URL
        frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:3000')
        reset_url = f"{frontend_url}/reset-password/{token}"

        # Send reset email
        try:
            send_password_reset_email(user, token, reset_url)
            logger.info(f"Password reset email sent to {user.email}")
        except Exception as email_error:
            logger.error(f"Failed to send password reset email to {user.email}: {email_error}")
            # Delete the token if email fails
            reset_token.delete()
            return Response({
                'error': 'Failed to send reset email. Please try again later.'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        return Response({
            'success': True,
            'message': 'If an account with this email exists, you will receive a password reset link shortly.'
        }, status=status.HTTP_200_OK)

    except Exception as e:
        logger.error(f"Password reset request failed: {str(e)}")
        import traceback
        logger.error(f"Full traceback: {traceback.format_exc()}")
        return Response({
            'error': 'Failed to process password reset request',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([AllowAny])
def reset_password_confirm(request):
    """
    Confirm password reset with token and set new password
    """
    try:
        token = request.data.get('token', '').strip()
        new_password = request.data.get('new_password', '')
        confirm_password = request.data.get('confirm_password', '')

        if not all([token, new_password, confirm_password]):
            return Response({
                'error': 'Token, new password, and password confirmation are required'
            }, status=status.HTTP_400_BAD_REQUEST)

        if new_password != confirm_password:
            return Response({
                'error': 'Passwords do not match'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Find and validate token
        try:
            reset_token = PasswordResetToken.objects.get(token=token)
        except PasswordResetToken.DoesNotExist:
            return Response({
                'error': 'Invalid or expired reset token'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Check if token is valid (not used and not expired)
        if not reset_token.is_valid():
            return Response({
                'error': 'Invalid or expired reset token'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Validate new password
        try:
            validate_password(new_password, reset_token.user)
        except ValidationError as e:
            return Response({
                'error': 'Password validation failed',
                'details': list(e.messages)
            }, status=status.HTTP_400_BAD_REQUEST)

        # Update user password
        user = reset_token.user
        user.set_password(new_password)
        user.save()

        # Mark token as used
        reset_token.mark_as_used()

        # Invalidate all other reset tokens for this user
        PasswordResetToken.objects.filter(
            user=user,
            used=False
        ).exclude(id=reset_token.id).update(used=True, used_at=timezone.now())

        logger.info(f"Password successfully reset for user {user.username}")

        return Response({
            'success': True,
            'message': 'Password has been reset successfully. You can now log in with your new password.'
        }, status=status.HTTP_200_OK)

    except Exception as e:
        logger.error(f"Password reset confirmation failed: {str(e)}")
        return Response({
            'error': 'Failed to reset password',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
