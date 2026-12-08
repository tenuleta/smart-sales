from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.contrib.auth.models import User
from .models import Notification, UserProfile, Product, Inventory
from .services.product_analysis import ProductAnalysisService
from .services.forecasting import ForecastingService
from django.db.models import Q
import logging

logger = logging.getLogger(__name__)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_notifications(request):
    """
    Get notifications for the current user
    """
    try:
        user = request.user
        
        # Get notifications for the user
        notifications = Notification.objects.filter(user=user).order_by('-created_at')[:20]
        
        # Count unread notifications
        unread_count = Notification.objects.filter(user=user, is_read=False).count()
        
        notifications_data = []
        for notification in notifications:
            notifications_data.append({
                'id': notification.id,
                'title': notification.title,
                'message': notification.message,
                'notification_type': notification.notification_type,
                'is_read': notification.is_read,
                'created_at': notification.created_at.isoformat(),
                'related_object_id': notification.related_object_id,
                'related_object_type': notification.related_object_type,
            })
        
        return Response({
            'notifications': notifications_data,
            'unread_count': unread_count
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            'error': 'Failed to get notifications',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_notification_read(request, notification_id):
    """
    Mark a specific notification as read
    """
    try:
        user = request.user
        
        notification = Notification.objects.get(id=notification_id, user=user)
        notification.is_read = True
        notification.save()
        
        return Response({
            'success': True,
            'message': 'Notification marked as read'
        }, status=status.HTTP_200_OK)
        
    except Notification.DoesNotExist:
        return Response({
            'error': 'Notification not found'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({
            'error': 'Failed to mark notification as read',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_all_notifications_read(request):
    """
    Mark all notifications as read for the current user
    """
    try:
        user = request.user
        
        Notification.objects.filter(user=user, is_read=False).update(is_read=True)
        
        return Response({
            'success': True,
            'message': 'All notifications marked as read'
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            'error': 'Failed to mark all notifications as read',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def create_notification(user, title, message, notification_type, related_object_id=None, related_object_type=None):
    """
    Helper function to create notifications
    """
    try:
        notification = Notification.objects.create(
            user=user,
            title=title,
            message=message,
            notification_type=notification_type,
            related_object_id=related_object_id,
            related_object_type=related_object_type
        )
        return notification
    except Exception as e:
        print(f"Error creating notification: {e}")
        return None


def notify_managers_of_sale(sale):
    """
    Notify all managers when a sale is created
    """
    try:
        # Get all users with manager or admin roles
        manager_profiles = UserProfile.objects.filter(
            Q(role__name='manager') | Q(role__name='admin')
        ).select_related('user', 'role')
        
        for profile in manager_profiles:
            create_notification(
                user=profile.user,
                title="New Sale Created",
                message=f"A new sale of ${sale.total} was created by {sale.employee.username if sale.employee else 'Unknown'} for customer {sale.customer.name}",
                notification_type='sale_created',
                related_object_id=sale.id,
                related_object_type='sale'
            )
    except Exception as e:
        print(f"Error notifying managers of sale: {e}")


def notify_managers_of_low_stock(product, current_stock):
    """
    Notify managers of low stock
    """
    try:
        # Get all users with manager or admin roles
        manager_profiles = UserProfile.objects.filter(
            Q(role__name='manager') | Q(role__name='admin')
        ).select_related('user', 'role')
        
        for profile in manager_profiles:
            create_notification(
                user=profile.user,
                title="Low Stock Alert",
                message=f"Product '{product.name}' is running low on stock. Current stock: {current_stock}, Reorder level: {product.inventory.reorder_level}",
                notification_type='low_stock',
                related_object_id=product.id,
                related_object_type='product'
            )
    except Exception as e:
        print(f"Error notifying managers of low stock: {e}")


def notify_admins_of_user_registration(new_user):
    """
    Notify admins when a new user registers
    """
    try:
        # Get all users with admin role
        admin_profiles = UserProfile.objects.filter(
            role__name='admin'
        ).select_related('user', 'role')
        
        for profile in admin_profiles:
            create_notification(
                user=profile.user,
                title="New User Registered",
                message=f"New user '{new_user.username}' has registered and needs role assignment",
                notification_type='user_registered',
                related_object_id=new_user.id,
                related_object_type='user'
            )
    except Exception as e:
        print(f"Error notifying admins of user registration: {e}")


def notify_user_of_role_change(target_user, new_role, changed_by):
    """
    Notify user when their role is changed
    """
    try:
        role_name = new_role.display_name if new_role else "No Role"
        create_notification(
            user=target_user,
            title="Role Updated",
            message=f"Your role has been updated to '{role_name}' by {changed_by.username}",
            notification_type='role_changed',
            related_object_id=new_role.id if new_role else None,
            related_object_type='role'
        )
    except Exception as e:
        print(f"Error notifying user of role change: {e}")


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def generate_inventory_notifications(request):
    """
    Generate notifications based on product performance analysis
    """
    try:
        # Check if user is manager or admin
        user_profile = getattr(request.user, 'profile', None)
        if not user_profile or user_profile.role_name not in ['manager', 'admin']:
            return Response({
                'error': 'Only managers and admins can generate inventory notifications'
            }, status=status.HTTP_403_FORBIDDEN)

        period = request.data.get('period', 'last_30_days')

        # Get product performance analysis
        analysis_service = ProductAnalysisService()
        recommendations = analysis_service.get_inventory_recommendations(period)

        notifications_created = {
            'restock': 0,
            'reduce': 0,
            'discontinuation': 0,
            'total': 0
        }

        # Get managers and admins to notify
        managers_and_admins = User.objects.filter(
            profile__role__name__in=['manager', 'admin'],
            is_active=True
        )

        # Create notifications for each recommendation
        for recommendation in recommendations['recommendations']:
            notification_type = _get_notification_type(recommendation['action'])
            message = _create_notification_message(recommendation)

            # Create notification for each manager/admin
            for user in managers_and_admins:
                create_notification(
                    user=user,
                    title=f"{notification_type}: {recommendation['product_name']}",
                    message=message,
                    notification_type=recommendation['action'],
                    related_object_id=recommendation['product_id'],
                    related_object_type='product'
                )

                # Count notifications by type
                if recommendation['action'] == 'increase_stock':
                    notifications_created['restock'] += 1
                elif recommendation['action'] == 'reduce_stock':
                    notifications_created['reduce'] += 1
                elif recommendation['action'] == 'consider_discontinuation':
                    notifications_created['discontinuation'] += 1

                notifications_created['total'] += 1

        # Also create performance alerts
        alerts_created = _create_performance_alerts(period, managers_and_admins)

        return Response({
            'message': 'Inventory notifications generated successfully',
            'notifications_created': notifications_created,
            'performance_alerts_created': alerts_created,
            'analysis_period': period,
            'recommendations_processed': len(recommendations['recommendations'])
        }, status=status.HTTP_201_CREATED)

    except Exception as e:
        logger.error(f"Error generating inventory notifications: {e}")
        return Response({
            'error': 'Failed to generate inventory notifications',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def _get_notification_type(action):
    """Get user-friendly notification type name."""
    type_mapping = {
        'increase_stock': 'Restock Recommendation',
        'reduce_stock': 'Reduce Inventory',
        'consider_discontinuation': 'Discontinuation Candidate'
    }
    return type_mapping.get(action, 'Inventory Action')


def _create_notification_message(recommendation):
    """Create detailed notification message."""
    if recommendation['action'] == 'increase_stock':
        return (
            f"Recommend increasing stock for {recommendation['product_name']} "
            f"from {recommendation['current_stock']} to {recommendation['suggested_stock']} units. "
            f"Reason: {recommendation['reason']}"
        )
    elif recommendation['action'] == 'reduce_stock':
        return (
            f"Recommend reducing stock for {recommendation['product_name']} "
            f"from {recommendation['current_stock']} to {recommendation['suggested_stock']} units. "
            f"Reason: {recommendation['reason']}"
        )
    elif recommendation['action'] == 'consider_discontinuation':
        return (
            f"Consider discontinuing {recommendation['product_name']}. "
            f"Current stock: {recommendation['current_stock']} units. "
            f"Reason: {recommendation['reason']}"
        )
    else:
        return f"Action recommended for {recommendation['product_name']}: {recommendation['reason']}"


def _create_performance_alerts(period, managers_and_admins):
    """Create alerts for significant performance changes."""
    try:
        analysis_service = ProductAnalysisService()
        classification = analysis_service.classify_products_by_performance(period)

        alerts_created = 0

        # Alert for top performers with low stock
        for product_data in classification['top_performers'][:5]:  # Top 5
            try:
                inventory = Inventory.objects.get(product_id=product_data['id'])
                if inventory.quantity_in_stock <= inventory.reorder_level:
                    message = (
                        f"Top performer {product_data['name']} is running low on stock! "
                        f"Current stock: {inventory.quantity_in_stock}, "
                        f"Reorder level: {inventory.reorder_level}. "
                        f"Revenue in {period}: ${product_data['total_revenue']:.2f}"
                    )

                    for user in managers_and_admins:
                        create_notification(
                            user=user,
                            title=f"Stock Alert: Top Performer {product_data['name']}",
                            message=message,
                            notification_type='performance_alert',
                            related_object_id=product_data['id'],
                            related_object_type='product'
                        )
                        alerts_created += 1

            except Inventory.DoesNotExist:
                continue

        # Alert for underperformers
        for product_data in classification['underperformers'][:3]:  # Top 3 underperformers
            if 'decline_percentage' in product_data:
                message = (
                    f"Product {product_data['name']} is underperforming with "
                    f"{product_data['decline_percentage']:.1f}% decline in sales. "
                    f"Consider reducing inventory or investigating causes."
                )

                for user in managers_and_admins:
                    create_notification(
                        user=user,
                        title=f"Performance Alert: {product_data['name']} Declining",
                        message=message,
                        notification_type='performance_alert',
                        related_object_id=product_data['id'],
                        related_object_type='product'
                    )
                    alerts_created += 1

        return alerts_created

    except Exception as e:
        logger.error(f"Error creating performance alerts: {e}")
        return 0
