from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
import logging

class Command(BaseCommand):
    help = 'Debug user login data and fix active users dashboard issues'

    def add_arguments(self, parser):
        parser.add_argument(
            '--fix-null-logins',
            action='store_true',
            help='Set last_login to date_joined for users with null last_login',
        )
        parser.add_argument(
            '--update-recent-logins',
            action='store_true',
            help='Update last_login for all users to simulate recent activity',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('=== User Login Debug Report ==='))
        
        # Get all users
        all_users = User.objects.select_related('profile', 'profile__role').all()
        total_users = all_users.count()
        
        self.stdout.write(f'Total users in system: {total_users}')
        
        # Check users with null last_login
        null_login_users = all_users.filter(last_login__isnull=True)
        self.stdout.write(f'Users with null last_login: {null_login_users.count()}')
        
        # Check users with recent logins
        now = timezone.now()
        thirty_days_ago = now - timedelta(days=30)
        seven_days_ago = now - timedelta(days=7)
        one_day_ago = now - timedelta(days=1)
        
        recent_30_days = all_users.filter(last_login__gte=thirty_days_ago).count()
        recent_7_days = all_users.filter(last_login__gte=seven_days_ago).count()
        recent_24_hours = all_users.filter(last_login__gte=one_day_ago).count()
        
        self.stdout.write(f'Users active in last 30 days: {recent_30_days}')
        self.stdout.write(f'Users active in last 7 days: {recent_7_days}')
        self.stdout.write(f'Users active in last 24 hours: {recent_24_hours}')
        
        self.stdout.write('\n=== Individual User Details ===')
        for user in all_users:
            role_name = 'No Role'
            try:
                if user.profile and user.profile.role:
                    role_name = user.profile.role.name
            except:
                pass
            
            self.stdout.write(
                f'User: {user.username:15} | '
                f'Role: {role_name:12} | '
                f'Last Login: {user.last_login or "Never":25} | '
                f'Date Joined: {user.date_joined.strftime("%Y-%m-%d %H:%M:%S"):20} | '
                f'Active: {user.is_active}'
            )
        
        # Fix null logins if requested
        if options['fix_null_logins']:
            self.stdout.write('\n=== Fixing Null Last Login Values ===')
            fixed_count = 0
            for user in null_login_users:
                user.last_login = user.date_joined
                user.save()
                fixed_count += 1
                self.stdout.write(f'Fixed {user.username}: set last_login to {user.date_joined}')
            
            self.stdout.write(self.style.SUCCESS(f'Fixed {fixed_count} users with null last_login'))
        
        # Update recent logins if requested (for testing)
        if options['update_recent_logins']:
            self.stdout.write('\n=== Updating Recent Login Times (for testing) ===')
            updated_count = 0
            for i, user in enumerate(all_users):
                # Spread logins across the last 30 days
                days_ago = i % 30
                user.last_login = now - timedelta(days=days_ago, hours=i % 24)
                user.save()
                updated_count += 1
                self.stdout.write(f'Updated {user.username}: last_login = {user.last_login}')
            
            self.stdout.write(self.style.SUCCESS(f'Updated {updated_count} users with test login times'))
        
        self.stdout.write('\n=== Timezone Information ===')
        self.stdout.write(f'Current timezone: {timezone.get_current_timezone()}')
        self.stdout.write(f'Current time: {now}')
        self.stdout.write(f'30 days ago: {thirty_days_ago}')
        self.stdout.write(f'7 days ago: {seven_days_ago}')
        self.stdout.write(f'1 day ago: {one_day_ago}')
        
        self.stdout.write(self.style.SUCCESS('\n=== Debug Report Complete ==='))
