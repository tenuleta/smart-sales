from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView
from . import views
from . import auth_views
from . import role_views
from . import notification_views
from . import category_views

router = DefaultRouter()
router.register(r'customers', views.CustomerViewSet)
router.register(r'products', views.ProductViewSet)
router.register(r'sales', views.SaleViewSet)
router.register(r'sale-items', views.SaleItemViewSet)
router.register(r'inventory', views.InventoryViewSet)
router.register(r'forecasts', views.ForecastViewSet)
router.register(r'users', views.UserViewSet)
router.register(r'roles', role_views.RoleViewSet)
router.register(r'categories', category_views.CategoryViewSet)

urlpatterns = [
    path('', views.home, name='home'),  # Homepage
    path('api/', include(router.urls)),
    path('api/dashboard/', views.dashboard_stats, name='dashboard_stats'),
    path('api/analytics/', views.analytics_data, name='analytics_data'),
    path('api/active-users/', views.active_users_data, name='active_users_data'),
    path('api/out-of-stock/', views.out_of_stock_products, name='out_of_stock_products'),
    path('api/low-stock-alerts/', views.low_stock_alerts_endpoint, name='low_stock_alerts'),

    # Authentication URLs
    path('api/auth/register/', auth_views.register, name='register'),
    path('api/auth/login/', auth_views.login, name='login'),
    path('api/auth/logout/', auth_views.logout, name='logout'),
    path('api/auth/profile/', auth_views.user_profile, name='user_profile'),
    path('api/auth/change-password/', auth_views.change_password, name='change_password'),
    path('api/auth/create-user/', auth_views.create_user, name='create_user'),
    path('api/auth/test-update-last-login/', auth_views.test_update_last_login, name='test_update_last_login'),
    path('api/auth/debug-login-info/', auth_views.debug_user_login_info, name='debug_user_login_info'),
    path('api/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # Password Reset URLs
    path('api/auth/request-password-reset/', auth_views.request_password_reset, name='request_password_reset'),
    path('api/auth/reset-password-confirm/', auth_views.reset_password_confirm, name='reset_password_confirm'),

    # Role Management URLs
    path('api/role-management/assign/', role_views.assign_role, name='assign_role'),
    path('api/role-management/change/', role_views.change_role, name='change_role'),
    path('api/role-management/toggle-status/', role_views.toggle_user_status, name='toggle_user_status'),
    path('api/role-management/available/', role_views.get_available_roles, name='available_roles'),
    path('api/role-management/users/', role_views.get_users_with_roles, name='users_with_roles'),
    path('api/profile/', role_views.get_user_profile, name='get_user_profile'),

    # Notification URLs
    path('api/notifications/', notification_views.get_notifications, name='get_notifications'),
    path('api/notifications/<int:notification_id>/read/', notification_views.mark_notification_read, name='mark_notification_read'),
    path('api/notifications/mark-all-read/', notification_views.mark_all_notifications_read, name='mark_all_notifications_read'),
    path('api/notifications/generate_inventory_notifications/', notification_views.generate_inventory_notifications, name='generate_inventory_notifications'),

    # Reports URLs
    path('api/reports/sales-performance/', views.sales_performance_report, name='sales_performance_report'),
    path('api/reports/sales-rep-performance/', views.sales_rep_performance_report, name='sales_rep_performance_report'),
    path('api/reports/financial/', views.financial_report, name='financial_report'),
    path('api/reports/detailed/', views.detailed_report, name='detailed_report'),
    path('api/reports/detailed/export/', views.export_detailed_report, name='export_detailed_report'),
    path('api/reports/export/', views.export_report, name='export_report'),
    path('api/reports/financial/export/', views.export_financial_report, name='export_financial_report'),
]
