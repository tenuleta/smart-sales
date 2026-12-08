from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.db import connection
from sales.models import Role, UserProfile

class Command(BaseCommand):
    help = 'Set up PostgreSQL database with initial data and users'

    def add_arguments(self, parser):
        parser.add_argument(
            '--skip-users',
            action='store_true',
            help='Skip user creation',
        )

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🔧 Setting up PostgreSQL database...')
        )

        # Test database connection
        try:
            with connection.cursor() as cursor:
                cursor.execute('SELECT version()')
                version = cursor.fetchone()[0]
                self.stdout.write(
                    self.style.SUCCESS(f'✅ Connected to PostgreSQL: {version}')
                )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Database connection failed: {e}')
            )
            return

        if not options['skip_users']:
            self.create_roles()
            self.create_users()

        self.stdout.write(
            self.style.SUCCESS('🎉 PostgreSQL setup completed!')
        )

    def create_roles(self):
        """Create user roles"""
        self.stdout.write('🔧 Creating user roles...')
        
        roles_data = [
            ('admin', 'Administrator', 'Full system access'),
            ('manager', 'Manager', 'Management access with analytics'),
            ('salesperson', 'Salesperson', 'Sales operations access'),
        ]

        for name, display_name, description in roles_data:
            role, created = Role.objects.get_or_create(
                name=name,
                defaults={
                    'display_name': display_name,
                    'description': description
                }
            )
            if created:
                self.stdout.write(f'✅ {display_name} role created')
            else:
                self.stdout.write(f'ℹ️ {display_name} role already exists')

    def create_users(self):
        """Create initial users"""
        self.stdout.write('👤 Creating initial users...')

        # Get roles
        admin_role = Role.objects.get(name='admin')
        manager_role = Role.objects.get(name='manager')
        salesperson_role = Role.objects.get(name='salesperson')

        users_data = [
            {
                'username': 'admin',
                'email': 'admin@smartsales.com',
                'password': 'admin123',
                'first_name': 'System',
                'last_name': 'Administrator',
                'is_superuser': True,
                'role': admin_role,
                'phone': '+251911000001',
                'department': 'Administration'
            },
            {
                'username': 'manager',
                'email': 'manager@smartsales.com',
                'password': 'manager123',
                'first_name': 'Sales',
                'last_name': 'Manager',
                'is_superuser': False,
                'role': manager_role,
                'phone': '+251911000002',
                'department': 'Sales Management'
            },
            {
                'username': 'salesperson',
                'email': 'sales@smartsales.com',
                'password': 'sales123',
                'first_name': 'Sales',
                'last_name': 'Person',
                'is_superuser': False,
                'role': salesperson_role,
                'phone': '+251911000003',
                'department': 'Sales'
            }
        ]

        for user_data in users_data:
            if not User.objects.filter(username=user_data['username']).exists():
                # Create user
                if user_data['is_superuser']:
                    user = User.objects.create_superuser(
                        username=user_data['username'],
                        email=user_data['email'],
                        password=user_data['password'],
                        first_name=user_data['first_name'],
                        last_name=user_data['last_name']
                    )
                else:
                    user = User.objects.create_user(
                        username=user_data['username'],
                        email=user_data['email'],
                        password=user_data['password'],
                        first_name=user_data['first_name'],
                        last_name=user_data['last_name']
                    )

                # Create profile
                UserProfile.objects.create(
                    user=user,
                    role=user_data['role'],
                    phone=user_data['phone'],
                    department=user_data['department']
                )

                self.stdout.write(
                    self.style.SUCCESS(
                        f'✅ {user_data["role"].display_name} user created: '
                        f'{user_data["username"]} / {user_data["password"]}'
                    )
                )
            else:
                self.stdout.write(
                    f'ℹ️ {user_data["username"]} user already exists'
                )
