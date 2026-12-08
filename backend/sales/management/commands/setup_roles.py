from django.core.management.base import BaseCommand
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from sales.models import Role, Customer, Product, Sale, SaleItem, Inventory, Forecast, UserProfile
from django.contrib.auth.models import User


class Command(BaseCommand):
    help = 'Set up roles and permissions for the Smart Sales application'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Setting up roles and permissions...'))
        
        # Create roles
        self.create_roles()
        
        # Set up permissions for each role
        self.setup_admin_permissions()
        self.setup_manager_permissions()
        self.setup_salesperson_permissions()
        
        self.stdout.write(self.style.SUCCESS('\n🎉 Roles and permissions setup completed!'))
        self.stdout.write('\nCreated roles:')
        self.stdout.write('• Admin - Full system access')
        self.stdout.write('• Manager - All model permissions except user deletion')
        self.stdout.write('• Salesperson - Limited permissions (view all, create/edit sales and customers)')
        
        self.stdout.write('\nTo assign roles to users, use the Django admin or API endpoints.')

    def create_roles(self):
        """Create the three main roles"""
        roles_data = [
            {
                'name': 'admin',
                'display_name': 'Administrator',
                'description': 'Full system access with all permissions'
            },
            {
                'name': 'manager',
                'display_name': 'Manager',
                'description': 'Management access with permissions on all models'
            },
            {
                'name': 'salesperson',
                'display_name': 'Salesperson',
                'description': 'Limited access for sales operations and customer management'
            }
        ]
        
        for role_data in roles_data:
            role, created = Role.objects.get_or_create(
                name=role_data['name'],
                defaults={
                    'display_name': role_data['display_name'],
                    'description': role_data['description']
                }
            )
            
            if created:
                self.stdout.write(f'✓ Created role: {role.display_name}')
            else:
                self.stdout.write(f'• Role already exists: {role.display_name}')

    def setup_admin_permissions(self):
        """Set up permissions for Admin role"""
        try:
            admin_role = Role.objects.get(name='admin')
            
            # Admin gets all permissions
            all_permissions = Permission.objects.all()
            admin_role.permissions.set(all_permissions)
            
            self.stdout.write(f'✓ Admin role configured with {all_permissions.count()} permissions')
            
        except Role.DoesNotExist:
            self.stdout.write(self.style.ERROR('Admin role not found'))

    def setup_manager_permissions(self):
        """Set up permissions for Manager role"""
        try:
            manager_role = Role.objects.get(name='manager')
            
            # Get content types for our models
            model_classes = [Customer, Product, Sale, SaleItem, Inventory, Forecast, UserProfile]
            
            permissions = []
            
            # Manager gets all permissions on business models
            for model_class in model_classes:
                content_type = ContentType.objects.get_for_model(model_class)
                model_permissions = Permission.objects.filter(content_type=content_type)
                permissions.extend(model_permissions)
            
            # Manager gets view, add, change permissions on User model (but not delete)
            user_content_type = ContentType.objects.get_for_model(User)
            user_permissions = Permission.objects.filter(
                content_type=user_content_type,
                codename__in=['view_user', 'add_user', 'change_user']
            )
            permissions.extend(user_permissions)
            
            # Manager gets view permission on Role model
            role_content_type = ContentType.objects.get_for_model(Role)
            role_permissions = Permission.objects.filter(
                content_type=role_content_type,
                codename='view_role'
            )
            permissions.extend(role_permissions)
            
            manager_role.permissions.set(permissions)
            
            self.stdout.write(f'✓ Manager role configured with {len(permissions)} permissions')
            
        except Role.DoesNotExist:
            self.stdout.write(self.style.ERROR('Manager role not found'))

    def setup_salesperson_permissions(self):
        """Set up permissions for Salesperson role"""
        try:
            salesperson_role = Role.objects.get(name='salesperson')
            
            permissions = []
            
            # Salesperson permissions by model
            model_permissions = {
                Customer: ['view_customer', 'add_customer', 'change_customer'],
                Product: ['view_product'],
                Sale: ['view_sale', 'add_sale', 'change_sale'],
                SaleItem: ['view_saleitem', 'add_saleitem', 'change_saleitem'],
                Inventory: ['view_inventory'],
                Forecast: ['view_forecast'],
                User: ['view_user'],
                UserProfile: ['view_userprofile'],
                Role: ['view_role']
            }
            
            for model_class, permission_codenames in model_permissions.items():
                content_type = ContentType.objects.get_for_model(model_class)
                model_perms = Permission.objects.filter(
                    content_type=content_type,
                    codename__in=permission_codenames
                )
                permissions.extend(model_perms)
            
            salesperson_role.permissions.set(permissions)
            
            self.stdout.write(f'✓ Salesperson role configured with {len(permissions)} permissions')
            
        except Role.DoesNotExist:
            self.stdout.write(self.style.ERROR('Salesperson role not found'))

    def add_arguments(self, parser):
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Reset all roles and permissions',
        )
        
    def handle(self, *args, **options):
        if options['reset']:
            self.stdout.write(self.style.WARNING('Resetting all roles and permissions...'))
            Role.objects.all().delete()
        
        self.stdout.write(self.style.SUCCESS('Setting up roles and permissions...'))
        
        # Create roles
        self.create_roles()
        
        # Set up permissions for each role
        self.setup_admin_permissions()
        self.setup_manager_permissions()
        self.setup_salesperson_permissions()
        
        self.stdout.write(self.style.SUCCESS('\n🎉 Roles and permissions setup completed!'))
        self.stdout.write('\nCreated roles:')
        self.stdout.write('• Admin - Full system access')
        self.stdout.write('• Manager - All model permissions except user deletion')
        self.stdout.write('• Salesperson - Limited permissions (view all, create/edit sales and customers)')
        
        self.stdout.write('\nTo assign roles to users, use the Django admin or API endpoints.')
        self.stdout.write('\nExample usage:')
        self.stdout.write('  python manage.py setup_roles')
        self.stdout.write('  python manage.py setup_roles --reset  # Reset and recreate all roles')
