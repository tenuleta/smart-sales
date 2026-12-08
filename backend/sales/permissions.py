from rest_framework import permissions
from django.contrib.auth.models import User
from .models import UserProfile


class IsAdminRole(permissions.BasePermission):
    """
    Permission class to check if user has Admin role
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Superusers always have admin access
        if request.user.is_superuser:
            return True
            
        try:
            profile = request.user.profile
            return profile.role and profile.role.name == 'admin'
        except UserProfile.DoesNotExist:
            return False


class IsManagerOrAdminRole(permissions.BasePermission):
    """
    Permission class to check if user has Manager or Admin role
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        # Superusers always have admin access
        if request.user.is_superuser:
            return True

        try:
            profile = request.user.profile
            return profile.role and profile.role.name in ['admin', 'manager']
        except UserProfile.DoesNotExist:
            return False


class IsManagerRole(permissions.BasePermission):
    """
    Permission class to check if user has Manager role only (not admin)
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        # Superusers always have admin access, but for this permission we want manager only
        if request.user.is_superuser:
            return False

        try:
            profile = request.user.profile
            return profile.role and profile.role.name == 'manager'
        except UserProfile.DoesNotExist:
            return False


class IsManagerOrSalespersonRole(permissions.BasePermission):
    """
    Permission class to check if user has Manager or Salesperson role (excludes admin)
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        # Superusers have admin access, but for this permission we exclude admins
        if request.user.is_superuser:
            return False

        try:
            profile = request.user.profile
            return profile.role and profile.role.name in ['manager', 'salesperson']
        except UserProfile.DoesNotExist:
            return False


class IsSalespersonOrAbove(permissions.BasePermission):
    """
    Permission class to check if user has Salesperson, Manager, or Admin role
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Superusers always have admin access
        if request.user.is_superuser:
            return True
            
        try:
            profile = request.user.profile
            return profile.role and profile.role.name in ['admin', 'manager', 'salesperson']
        except UserProfile.DoesNotExist:
            return False


class RoleBasedPermission(permissions.BasePermission):
    """
    Custom permission class that checks permissions based on user role and action
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Superusers always have access
        if request.user.is_superuser:
            return True
            
        try:
            profile = request.user.profile
            if not profile.role:
                return False
                
            # Get the model name from the view
            model_name = getattr(view, 'queryset', None)
            if model_name:
                model_name = model_name.model._meta.model_name
            else:
                return False
            
            # Define role-based permissions
            role_permissions = self.get_role_permissions()
            user_role = profile.role.name
            
            if user_role not in role_permissions:
                return False
            
            # Check if the user's role has permission for this model and action
            allowed_models = role_permissions[user_role]
            
            if model_name not in allowed_models:
                return False
            
            # Check specific action permissions
            action = self.get_action_from_request(request, view)
            allowed_actions = allowed_models[model_name]
            
            return action in allowed_actions
            
        except UserProfile.DoesNotExist:
            return False
    
    def get_role_permissions(self):
        """
        Define permissions for each role
        """
        return {
            'admin': {
                'customer': ['view', 'add', 'change', 'delete'],
                'product': ['view', 'add', 'change', 'delete'],
                'category': ['view', 'add', 'change', 'delete'],
                'sale': ['view', 'add', 'change', 'delete'],
                'saleitem': ['view', 'add', 'change', 'delete'],
                'inventory': ['view', 'add', 'change', 'delete'],
                'forecast': ['view', 'add', 'change', 'delete'],
                'user': ['view', 'add', 'change', 'delete'],
                'userprofile': ['view', 'add', 'change', 'delete'],
                'role': ['view', 'add', 'change', 'delete'],
            },
            'manager': {
                'customer': ['view', 'add', 'change', 'delete'],
                'product': ['view', 'add', 'change', 'delete'],
                'category': ['view', 'add', 'change', 'delete'],
                'sale': ['view', 'add', 'change', 'delete'],
                'saleitem': ['view', 'add', 'change', 'delete'],
                'inventory': ['view', 'add', 'change', 'delete'],
                'forecast': ['view', 'add', 'change', 'delete'],
                'user': ['view', 'add', 'change'],
                'userprofile': ['view', 'add', 'change'],
                'role': ['view'],
            },
            'salesperson': {
                'customer': ['view', 'add', 'change'],
                'product': ['view'],
                'category': ['view'],
                'sale': ['view', 'add', 'change'],
                'saleitem': ['view', 'add', 'change'],
                'inventory': ['view'],
                'forecast': ['view'],
                'user': ['view'],
                'userprofile': ['view'],
                'role': ['view'],
            }
        }
    
    def get_action_from_request(self, request, view):
        """
        Determine the action from the request method and view action
        """
        if hasattr(view, 'action'):
            action_mapping = {
                'list': 'view',
                'retrieve': 'view',
                'create': 'add',
                'update': 'change',
                'partial_update': 'change',
                'destroy': 'delete',
            }
            return action_mapping.get(view.action, 'view')
        
        # Fallback to HTTP method mapping
        method_mapping = {
            'GET': 'view',
            'POST': 'add',
            'PUT': 'change',
            'PATCH': 'change',
            'DELETE': 'delete',
        }
        return method_mapping.get(request.method, 'view')


class CanManageRoles(permissions.BasePermission):
    """
    Permission to check if user can manage roles (assign/change roles)
    Only Admin and Manager roles can manage roles
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Superusers always have access
        if request.user.is_superuser:
            return True
            
        try:
            profile = request.user.profile
            return profile.role and profile.role.name in ['admin', 'manager']
        except UserProfile.DoesNotExist:
            return False
