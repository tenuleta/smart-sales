"""
Email utility functions for Smart Sales system
"""
import logging
from django.core.mail import send_mail, EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from django.contrib.auth.models import User
from .models import UserProfile, Role

logger = logging.getLogger(__name__)


def send_welcome_email(user, password, created_by, role):
    """
    Send welcome email to newly created user with login credentials

    Args:
        user: User object - the newly created user
        password: str - the temporary password for the user
        created_by: User object - the user who created this account
        role: Role object - the role assigned to the new user

    Returns:
        bool: True if email sent successfully, False otherwise

    Raises:
        Exception: If email sending fails and SEND_WELCOME_EMAILS is True
    """
    try:
        # Check if email sending is enabled
        if not getattr(settings, 'SEND_WELCOME_EMAILS', True):
            logger.info(f"Welcome email sending is disabled. Skipping email for user {user.username}")
            return True

        # Validate email configuration
        if not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD:
            error_msg = "Email configuration is incomplete. EMAIL_HOST_USER and EMAIL_HOST_PASSWORD must be set."
            logger.error(error_msg)
            raise Exception(error_msg)

        # Prepare login URL
        login_url = f"{getattr(settings, 'SITE_URL', 'http://localhost:3000')}/login"

        # Prepare email context
        context = {
            'user': user,
            'password': password,
            'created_by': created_by,
            'role': role,
            'site_url': getattr(settings, 'SITE_URL', 'http://localhost:3000'),
            'company_name': 'Smart Sales'
        }

        # Create email subject as requested
        subject = "Welcome to SmartSales System"

        # Create email body as requested
        text_content = f"""Hello {user.username}, your account has been created. Use the following credentials:
Username: {user.username}
Password: {password}
Login here: {login_url}

IMPORTANT: Please change your password after your first login for security purposes.

Best regards,
The Smart Sales Team"""

        # Try to render HTML template, fallback to text if template doesn't exist
        html_content = None
        try:
            html_content = render_to_string('emails/welcome_user.html', context)
        except Exception as template_error:
            logger.warning(f"Could not render HTML template: {template_error}. Using text-only email.")
        from_email = settings.DEFAULT_FROM_EMAIL
        to_email = [user.email]

        if html_content:
            # Create multipart email with HTML
            msg = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email=from_email,
                to=to_email
            )
            msg.attach_alternative(html_content, "text/html")
            msg.send()
        else:
            # Send simple text email
            send_mail(
                subject=subject,
                message=text_content,
                from_email=from_email,
                recipient_list=to_email,
                fail_silently=False
            )

        logger.info(f"Welcome email sent successfully to {user.email} for user {user.username}")
        return True

    except Exception as e:
        error_msg = f"Failed to send welcome email to {user.email} for user {user.username}: {str(e)}"
        logger.error(error_msg)
        # Re-raise the exception so it can be handled by the calling code
        raise Exception(error_msg)


def send_password_reset_email(user, reset_token, reset_url):
    """
    Send password reset email to user with secure reset link

    Args:
        user: User object - the user requesting password reset
        reset_token: str - the secure reset token
        reset_url: str - the complete reset URL with token

    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        # Validate email configuration for SMTP (unless using console backend)
        if settings.EMAIL_BACKEND == 'django.core.mail.backends.console.EmailBackend':
            logger.info("Using console email backend for development - emails will appear in console")
        elif settings.EMAIL_BACKEND == 'django.core.mail.backends.smtp.EmailBackend':
            logger.info("Using SMTP email backend - emails will be sent to real addresses")
            if not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD:
                error_msg = "SMTP email configuration is incomplete. EMAIL_HOST_USER and EMAIL_HOST_PASSWORD must be set."
                logger.error(error_msg)
                raise Exception(error_msg)
        else:
            logger.info(f"Using email backend: {settings.EMAIL_BACKEND}")

        # Email configuration
        subject = "Smart Sales - Password Reset Request"
        from_email = settings.DEFAULT_FROM_EMAIL
        to_email = [user.email]

        # Context for email template
        context = {
            'user': user,
            'reset_url': reset_url,
            'reset_token': reset_token,
            'site_name': 'Smart Sales',
            'expiry_hours': 24,
        }

        # Render email templates
        text_content = f"""
Dear {user.first_name or user.username},

You have requested to reset your password for your Smart Sales account.

Please click the link below to reset your password:
{reset_url}

This link will expire in 24 hours for security reasons.

If you did not request this password reset, please ignore this email. Your password will remain unchanged.

For security reasons, please do not share this link with anyone.

Best regards,
Smart Sales Team
        """.strip()

        # Try to render HTML template
        html_content = None
        try:
            html_content = render_to_string('emails/password_reset.html', context)
        except Exception as template_error:
            logger.warning(f"Could not render HTML template for password reset email: {template_error}")
            # Continue with text-only email

        if html_content:
            # Create multipart email with HTML
            msg = EmailMultiAlternatives(
                subject=subject,
                body=text_content,
                from_email=from_email,
                to=to_email
            )
            msg.attach_alternative(html_content, "text/html")
            msg.send()
        else:
            # Send simple text email
            send_mail(
                subject=subject,
                message=text_content,
                from_email=from_email,
                recipient_list=to_email,
                fail_silently=False
            )

        logger.info(f"Password reset email sent successfully to {user.email}")
        return True

    except Exception as e:
        error_msg = f"Failed to send password reset email to {user.email}: {str(e)}"
        logger.error(error_msg)
        # Re-raise the exception so it can be handled by the calling code
        raise Exception(error_msg)





def send_role_change_notification(user, old_role, new_role, changed_by):
    """
    Send notification email when user's role is changed
    
    Args:
        user: User object
        old_role: Role object - previous role
        new_role: Role object - new role
        changed_by: User object - who made the change
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        subject = 'Smart Sales - Your Role Has Been Updated'
        message = f"""
Hello {user.first_name} {user.last_name},

Your role in Smart Sales has been updated by {changed_by.first_name} {changed_by.last_name}.

Previous Role: {old_role.display_name if old_role else 'No Role'}
New Role: {new_role.display_name}

This change is effective immediately. Please log in to access your updated permissions.

Best regards,
The Smart Sales Team
        """
        
        from_email = settings.DEFAULT_FROM_EMAIL
        to_email = [user.email]
        
        send_mail(
            subject=subject,
            message=message,
            from_email=from_email,
            recipient_list=to_email,
            fail_silently=False
        )
        
        logger.info(f"Role change notification sent to {user.email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send role change notification to {user.email}: {str(e)}")
        return False


def send_account_deactivation_email(user, deactivated_by):
    """
    Send notification email when user account is deactivated
    
    Args:
        user: User object
        deactivated_by: User object - who deactivated the account
    
    Returns:
        bool: True if email sent successfully, False otherwise
    """
    try:
        subject = 'Smart Sales - Account Deactivated'
        message = f"""
Hello {user.first_name} {user.last_name},

Your Smart Sales account has been deactivated by {deactivated_by.first_name} {deactivated_by.last_name}.

You will no longer be able to access the Smart Sales system. If you believe this is an error, please contact your system administrator.

Best regards,
The Smart Sales Team
        """
        
        from_email = settings.DEFAULT_FROM_EMAIL
        to_email = [user.email]
        
        send_mail(
            subject=subject,
            message=message,
            from_email=from_email,
            recipient_list=to_email,
            fail_silently=False
        )
        
        logger.info(f"Account deactivation notification sent to {user.email}")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send account deactivation notification to {user.email}: {str(e)}")
        return False
