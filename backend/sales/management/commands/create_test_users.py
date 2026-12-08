from django.core.management.base import BaseCommand
from django.contrib.auth.models import User


class Command(BaseCommand):
    help = 'Create test users for the application'

    def handle(self, *args, **options):
        # Test user credentials
        test_users = [
            {
                'username': 'testuser',
                'email': 'test@example.com',
                'password': 'testpass123',
                'first_name': 'Test',
                'last_name': 'User',
                'is_superuser': False
            },
            {
                'username': 'admin',
                'email': 'admin@example.com',
                'password': 'admin123',
                'first_name': 'Admin',
                'last_name': 'User',
                'is_superuser': True
            }
        ]

        for user_data in test_users:
            username = user_data['username']
            
            if User.objects.filter(username=username).exists():
                self.stdout.write(
                    self.style.WARNING(f'User "{username}" already exists')
                )
                continue

            try:
                if user_data['is_superuser']:
                    user = User.objects.create_superuser(
                        username=user_data['username'],
                        email=user_data['email'],
                        password=user_data['password']
                    )
                else:
                    user = User.objects.create_user(
                        username=user_data['username'],
                        email=user_data['email'],
                        password=user_data['password'],
                        first_name=user_data['first_name'],
                        last_name=user_data['last_name']
                    )

                self.stdout.write(
                    self.style.SUCCESS(f'Successfully created user "{username}"')
                )
                
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Error creating user "{username}": {e}')
                )

        self.stdout.write(
            self.style.SUCCESS('\n🎉 Test users created! You can now log in with:')
        )
        self.stdout.write('Regular User: testuser / testpass123')
        self.stdout.write('Admin User: admin / admin123')
