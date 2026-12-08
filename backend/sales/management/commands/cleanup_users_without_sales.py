from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from sales.models import Sale, UserProfile
from django.db import transaction


class Command(BaseCommand):
    help = 'Remove user accounts that are not associated with any sales'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be deleted without actually deleting',
        )
        parser.add_argument(
            '--exclude-admins',
            action='store_true',
            default=True,
            help='Exclude admin and superuser accounts from deletion (default: True)',
        )
        parser.add_argument(
            '--exclude-users',
            nargs='*',
            default=[],
            help='List of usernames to exclude from deletion',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force deletion without confirmation prompt',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        exclude_admins = options['exclude_admins']
        exclude_users = options['exclude_users']
        force = options['force']

        self.stdout.write(
            self.style.SUCCESS('🔍 Finding users without sales...')
        )

        # Get users without sales
        users_without_sales = User.objects.filter(sales__isnull=True).distinct()

        # Apply filters
        if exclude_admins:
            users_without_sales = users_without_sales.filter(
                is_superuser=False,
                is_staff=False
            )

        if exclude_users:
            users_without_sales = users_without_sales.exclude(
                username__in=exclude_users
            )

        if not users_without_sales.exists():
            self.stdout.write(
                self.style.SUCCESS('✅ No users found that match the deletion criteria.')
            )
            return

        self.stdout.write(
            self.style.WARNING(f'Found {users_without_sales.count()} users without sales:')
        )

        # Display users to be deleted
        for user in users_without_sales:
            profile_info = ""
            try:
                profile = user.profile
                role_name = profile.role.display_name if profile.role else 'No Role'
                profile_info = f" (Role: {role_name})"
            except UserProfile.DoesNotExist:
                profile_info = " (No Profile)"

            self.stdout.write(
                f"  - {user.username} (ID: {user.id}) - {user.email}{profile_info}"
            )

        if dry_run:
            self.stdout.write(
                self.style.SUCCESS('\n🔍 DRY RUN: No users were actually deleted.')
            )
            return

        # Confirmation prompt
        if not force:
            self.stdout.write(
                self.style.WARNING('\n⚠️  WARNING: This action cannot be undone!')
            )
            confirm = input('Are you sure you want to delete these users? (yes/no): ')
            if confirm.lower() not in ['yes', 'y']:
                self.stdout.write(
                    self.style.SUCCESS('❌ Operation cancelled.')
                )
                return

        # Delete users
        self.stdout.write(
            self.style.SUCCESS('\n🗑️  Deleting users...')
        )

        deleted_count = 0
        with transaction.atomic():
            for user in users_without_sales:
                try:
                    username = user.username
                    user_id = user.id
                    
                    # Delete user (this will cascade to UserProfile due to OneToOneField)
                    user.delete()
                    
                    deleted_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(f"  ✅ Deleted user: {username} (ID: {user_id})")
                    )
                    
                except Exception as e:
                    self.stdout.write(
                        self.style.ERROR(f"  ❌ Error deleting user {user.username}: {e}")
                    )

        self.stdout.write(
            self.style.SUCCESS(f'\n🎉 Successfully deleted {deleted_count} users without sales.')
        )

        # Show remaining user count
        remaining_users = User.objects.count()
        self.stdout.write(
            self.style.SUCCESS(f'📊 Remaining users in system: {remaining_users}')
        )
