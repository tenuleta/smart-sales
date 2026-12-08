"""
Django management command to test email functionality
"""
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from django.conf import settings
from sales.models import Role, UserProfile
from sales.email_utils import send_welcome_email
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Test email sending functionality for Smart Sales system'

    def add_arguments(self, parser):
        parser.add_argument(
            '--email',
            type=str,
            help='Email address to send test email to',
            required=True
        )
        parser.add_argument(
            '--username',
            type=str,
            help='Test username for the email',
            default='testuser'
        )
        parser.add_argument(
            '--password',
            type=str,
            help='Test password for the email',
            default='TestPass123!'
        )

    def handle(self, *args, **options):
        email = options['email']
        username = options['username']
        password = options['password']

        self.stdout.write(self.style.SUCCESS('Starting email test...'))
        
        # Check email configuration
        self.stdout.write('Checking email configuration...')
        
        if not settings.EMAIL_HOST_USER:
            raise CommandError('EMAIL_HOST_USER is not configured')
        
        if not settings.EMAIL_HOST_PASSWORD:
            raise CommandError('EMAIL_HOST_PASSWORD is not configured')
            
        self.stdout.write(f'Email Host: {settings.EMAIL_HOST}')
        self.stdout.write(f'Email Port: {settings.EMAIL_PORT}')
        self.stdout.write(f'Email User: {settings.EMAIL_HOST_USER}')
        self.stdout.write(f'Email TLS: {settings.EMAIL_USE_TLS}')
        self.stdout.write(f'From Email: {settings.DEFAULT_FROM_EMAIL}')
        
        # Create or get test users
        try:
            # Create test user to receive email
            test_user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    'email': email,
                    'first_name': 'Test',
                    'last_name': 'User',
                    'is_active': True
                }
            )
            
            if not created:
                test_user.email = email
                test_user.save()
                
            self.stdout.write(f'Test user: {test_user.username} ({test_user.email})')
            
            # Get or create admin user (creator)
            admin_user, admin_created = User.objects.get_or_create(
                username='admin_test',
                defaults={
                    'email': 'admin@smartsales.com',
                    'first_name': 'Admin',
                    'last_name': 'User',
                    'is_staff': True,
                    'is_superuser': True
                }
            )
            
            # Get or create a role
            role, role_created = Role.objects.get_or_create(
                name='salesperson',
                defaults={
                    'display_name': 'Salesperson',
                    'description': 'Sales team member'
                }
            )
            
            if role_created:
                self.stdout.write(f'Created role: {role.name}')
            else:
                self.stdout.write(f'Using existing role: {role.name}')
            
            # Create user profile if it doesn't exist
            profile, profile_created = UserProfile.objects.get_or_create(
                user=test_user,
                defaults={'role': role}
            )
            
            if profile_created:
                self.stdout.write(f'Created user profile for {test_user.username}')
            
            # Test email sending
            self.stdout.write(f'Sending test email to {email}...')
            
            try:
                success = send_welcome_email(
                    user=test_user,
                    password=password,
                    created_by=admin_user,
                    role=role
                )
                
                if success:
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'✅ Email sent successfully to {email}!'
                        )
                    )
                    self.stdout.write('Check your email inbox for the welcome message.')
                else:
                    self.stdout.write(
                        self.style.ERROR(
                            '❌ Email sending failed (returned False)'
                        )
                    )
                    
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(
                        f'❌ Email sending failed with exception: {str(e)}'
                    )
                )
                raise CommandError(f'Email test failed: {str(e)}')
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Test setup failed: {str(e)}')
            )
            raise CommandError(f'Test setup failed: {str(e)}')
        
        self.stdout.write(
            self.style.SUCCESS('Email test completed successfully!')
        )
