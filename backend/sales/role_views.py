from rest_framework import status, viewsets
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from .models import Role, UserProfile
from .serializers import RoleSerializer, UserProfileSerializer
from .notification_views import notify_user_of_role_change, notify_admins_of_user_registration
from .permissions import CanManageRoles, IsAdminRole, IsManagerOrAdminRole


class RoleViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for managing roles
    """
    queryset = Role.objects.all()
    serializer_class = RoleSerializer
    permission_classes = [IsAuthenticated]
    
    def get_permissions(self):
        """
        Instantiates and returns the list of permissions that this view requires.
        """
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            permission_classes = [IsAdminRole]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]


@api_view(['POST'])
@permission_classes([CanManageRoles])
def assign_role(request):
    """
    Assign a role to a user
    """
    try:
        user_id = request.data.get('user_id')
        role_id = request.data.get('role_id')
        
        if not user_id or not role_id:
            return Response({
                'error': 'user_id and role_id are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Get user and role
        user = get_object_or_404(User, id=user_id)
        role = get_object_or_404(Role, id=role_id)
        
        # Get or create user profile
        profile, created = UserProfile.objects.get_or_create(user=user)
        
        # Assign role
        profile.role = role
        profile.save()
        
        return Response({
            'success': True,
            'message': f'Role "{role.display_name}" assigned to user "{user.username}"',
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'role': {
                    'id': role.id,
                    'name': role.name,
                    'display_name': role.display_name
                }
            }
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            'error': 'Failed to assign role',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([CanManageRoles])
def change_role(request):
    """
    Change a user's role
    """
    try:
        user_id = request.data.get('user_id')
        new_role_id = request.data.get('role_id')
        
        if not user_id or not new_role_id:
            return Response({
                'error': 'user_id and role_id are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Get user and new role
        user = get_object_or_404(User, id=user_id)
        new_role = get_object_or_404(Role, id=new_role_id)
        
        # Get user profile
        try:
            profile = user.profile
        except UserProfile.DoesNotExist:
            profile = UserProfile.objects.create(user=user)
        
        old_role = profile.role
        profile.role = new_role
        profile.save()

        # Notify user of role change
        notify_user_of_role_change(user, new_role, request.user)

        return Response({
            'success': True,
            'message': f'User "{user.username}" role changed from "{old_role.display_name if old_role else "No Role"}" to "{new_role.display_name}"',
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'old_role': {
                    'id': old_role.id,
                    'name': old_role.name,
                    'display_name': old_role.display_name
                } if old_role else None,
                'new_role': {
                    'id': new_role.id,
                    'name': new_role.name,
                    'display_name': new_role.display_name
                }
            }
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            'error': 'Failed to change role',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_user_profile(request):
    """
    Get current user's profile with role information
    """
    try:
        user = request.user
        
        # Get or create user profile
        profile, created = UserProfile.objects.get_or_create(user=user)
        
        return Response({
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'is_staff': user.is_staff,
                'is_superuser': user.is_superuser,
                'date_joined': user.date_joined,
            },
            'profile': {
                'id': profile.id,
                'phone': profile.phone,
                'department': profile.department,
                'hire_date': profile.hire_date,
                'is_active': profile.is_active,
                'role': {
                    'id': profile.role.id,
                    'name': profile.role.name,
                    'display_name': profile.role.display_name,
                    'description': profile.role.description
                } if profile.role else None,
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


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_available_roles(request):
    """
    Get available roles based on user permissions
    - Admins can see all roles
    - Managers can see manager and salesperson roles
    - Salespersons can see all roles (for display purposes only)
    """
    try:
        # Get current user's role
        current_user_role = None
        try:
            profile = request.user.profile
            if profile.role:
                current_user_role = profile.role.name
        except UserProfile.DoesNotExist:
            pass

        # Superusers can see all roles
        if request.user.is_superuser:
            roles = Role.objects.all()
        elif current_user_role == 'admin':
            # Admins can see all roles
            roles = Role.objects.all()
        elif current_user_role == 'manager':
            # Managers can see admin, manager and salesperson roles
            roles = Role.objects.filter(name__in=['admin', 'manager', 'salesperson'])
        else:
            # Salespersons and others can see all roles (for display purposes)
            # but they won't have permission to assign them
            roles = Role.objects.all()

        roles_data = []
        for role in roles:
            roles_data.append({
                'id': role.id,
                'name': role.name,
                'display_name': role.display_name,
                'description': role.description,
                'permissions_count': role.permissions.count(),
                'can_assign': can_user_assign_role(request.user, role)
            })

        return Response({
            'roles': roles_data,
            'current_user_role': current_user_role
        }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            'error': 'Failed to get available roles',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def can_user_assign_role(user, role):
    """
    Check if a user can assign a specific role
    """
    try:
        # Superusers can assign any role
        if user.is_superuser:
            return True

        profile = user.profile
        if not profile.role:
            return False

        current_role = profile.role.name
        target_role = role.name

        # Admins can assign any role
        if current_role == 'admin':
            return True

        # Managers can assign admin and salesperson roles
        if current_role == 'manager':
            return target_role == 'admin' or target_role == 'salesperson'

        # Salespersons cannot assign any roles
        return False

    except UserProfile.DoesNotExist:
        return False


@api_view(['GET'])
@permission_classes([IsManagerOrAdminRole])
def get_users_with_roles(request):
    """
    Get all users with their role information
    Only accessible by Manager and Admin roles
    """
    try:
        users = User.objects.all().select_related('profile__role')
        users_data = []
        
        for user in users:
            try:
                profile = user.profile
                role_info = {
                    'id': profile.role.id,
                    'name': profile.role.name,
                    'display_name': profile.role.display_name
                } if profile.role else None
            except UserProfile.DoesNotExist:
                role_info = None
            
            users_data.append({
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'is_active': user.is_active,
                'is_staff': user.is_staff,
                'is_superuser': user.is_superuser,
                'date_joined': user.date_joined,
                'role': role_info
            })
        
        return Response({
            'users': users_data
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            'error': 'Failed to get users with roles',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([CanManageRoles])
def toggle_user_status(request):
    """
    Toggle user active status (Admin/Manager only)
    """
    try:
        user_id = request.data.get('user_id')
        if not user_id:
            return Response({
                'error': 'user_id is required'
            }, status=status.HTTP_400_BAD_REQUEST)

        user = get_object_or_404(User, id=user_id)

        # Prevent deactivating admin users
        if user.is_superuser:
            return Response({
                'error': 'Cannot deactivate admin users'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Prevent managers from deactivating other managers or admins
        current_user_role = getattr(request.user.profile, 'role', None)
        target_user_role = getattr(user.profile, 'role', None)

        if current_user_role and current_user_role.name == 'manager':
            if target_user_role and target_user_role.name in ['admin', 'manager']:
                return Response({
                    'error': 'Managers cannot deactivate admin or manager users'
                }, status=status.HTTP_403_FORBIDDEN)

        # Toggle user status
        user.is_active = not user.is_active
        user.save()

        # Also update profile status if exists
        if hasattr(user, 'profile'):
            user.profile.is_active = user.is_active
            user.profile.save()

        return Response({
            'success': True,
            'message': f'User {"activated" if user.is_active else "deactivated"} successfully',
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'is_active': user.is_active,
                'is_staff': user.is_staff,
                'is_superuser': user.is_superuser,
                'date_joined': user.date_joined,
            }
        }, status=status.HTTP_200_OK)

    except Exception as e:
        return Response({
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
