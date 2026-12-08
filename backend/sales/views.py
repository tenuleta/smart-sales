from django.http import JsonResponse, HttpResponse
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, action, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from django.contrib.auth.models import User
from django.db.models import Sum, F, Count, Q, Avg
from django.db import transaction
from datetime import datetime, timedelta
from collections import Counter
import io
import csv
import json
from .models import Customer, Product, Sale, SaleItem, Inventory, Forecast, UserProfile
from .services.product_analysis import ProductAnalysisService
from .services.reporting import ReportService
from .serializers import (
    CustomerSerializer, ProductSerializer, SaleSerializer,
    SaleItemSerializer, InventorySerializer, ForecastSerializer,
    ForecastGenerationSerializer, UserSerializer, UserWithRoleSerializer, ExpenseSerializer
)
from .permissions import RoleBasedPermission, IsSalespersonOrAbove, IsManagerOrAdminRole, IsManagerRole, IsManagerOrSalespersonRole
from .notification_views import notify_managers_of_sale, notify_managers_of_low_stock

# Create your views here.

def home(request):
    """API Homepage"""
    return JsonResponse({
        'message': 'Welcome to Smart Sales API',
        'endpoints': {
            'customers': '/api/customers/',
            'products': '/api/products/',
            'sales': '/api/sales/',
            'inventory': '/api/inventory/',
            'forecasts': '/api/forecasts/',
            'dashboard': '/api/dashboard/',
            'admin': '/admin/'
        },
        'status': 'API is running successfully!'
    })

class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    permission_classes = [IsSalespersonOrAbove]

    @action(detail=True, methods=['get'], url_path='behavior')
    def behavior_analytics(self, request, pk=None):
        """Get customer behavior analytics data with role-based access control"""
        try:
            customer = self.get_object()

            # Get user role for access control
            user_role = 'salesperson'  # default
            try:
                profile = request.user.profile
                if profile.role:
                    user_role = profile.role.name
            except Exception as e:
                print(f"Error getting user role: {e}")
                pass

            # Basic analytics available to all roles (Salesperson and above)
            customer_sales = Sale.objects.filter(customer=customer).order_by('date')

            # Purchase timeline data
            purchase_timeline = []
            for sale in customer_sales:
                purchase_timeline.append({
                    'date': sale.date.strftime('%Y-%m-%d'),
                    'amount': float(sale.total),
                    'order_id': sale.id,
                    'payment_method': sale.payment_method
                })

            # Favorite products (most frequently purchased)
            favorite_products_data = SaleItem.objects.filter(
                sale__customer=customer
            ).values('product__name').annotate(
                total_quantity=Sum('quantity'),
                total_spent=Sum(F('quantity') * F('price')),
                purchase_count=Count('sale', distinct=True)
            ).order_by('-total_quantity')[:10]

            favorite_products = []
            for item in favorite_products_data:
                favorite_products.append({
                    'product_name': item['product__name'],
                    'total_quantity': item['total_quantity'],
                    'total_spent': float(item['total_spent'] or 0),
                    'purchase_count': item['purchase_count']
                })

            # Basic customer stats
            total_spent = customer_sales.aggregate(Sum('total'))['total__sum'] or 0
            total_orders = customer_sales.count()
            avg_order_value = total_spent / total_orders if total_orders > 0 else 0

            # Calculate customer activity frequency
            if customer_sales.exists():
                first_purchase = customer_sales.first().date
                last_purchase = customer_sales.last().date
                days_active = (last_purchase - first_purchase).days + 1
                purchase_frequency = total_orders / max(days_active, 1) * 30  # purchases per month
            else:
                purchase_frequency = 0

            response_data = {
                'customer_id': customer.id,
                'customer_name': customer.name,
                'purchase_timeline': purchase_timeline,
                'favorite_products': favorite_products,
                'basic_stats': {
                    'total_spent': float(total_spent),
                    'total_orders': total_orders,
                    'avg_order_value': float(avg_order_value),
                    'purchase_frequency_per_month': round(purchase_frequency, 2)
                },
                'user_role': user_role
            }

            # Advanced analytics only for Managers and Admins
            if user_role in ['admin', 'manager']:
                # Customer segmentation
                segment = self._classify_customer_segment(total_spent, total_orders, purchase_frequency)

                # Recommended products based on similar customers
                recommended_products = self._get_recommended_products(customer, user_role)

                # Purchase patterns analysis
                purchase_patterns = self._analyze_purchase_patterns(customer_sales)

                response_data['advanced_analytics'] = {
                    'customer_segment': segment,
                    'recommended_products': recommended_products,
                    'purchase_patterns': purchase_patterns,
                    'seasonal_trends': self._get_seasonal_trends(customer_sales)
                }

            return Response(response_data)

        except Exception as e:
            print(f"Error in behavior_analytics: {str(e)}")
            import traceback
            traceback.print_exc()
            return Response({
                'error': f'Failed to fetch behavior analytics: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def _classify_customer_segment(self, total_spent, total_orders, purchase_frequency):
        """Classify customer into segments based on spending and frequency"""
        if total_spent >= 10000 and purchase_frequency >= 2:
            return {
                'segment': 'VIP',
                'description': 'High-value customer with frequent purchases',
                'color': '#10b981'  # green
            }
        elif total_spent >= 5000 or purchase_frequency >= 1:
            return {
                'segment': 'Regular',
                'description': 'Consistent customer with moderate spending',
                'color': '#3b82f6'  # blue
            }
        elif total_orders >= 3:
            return {
                'segment': 'Occasional',
                'description': 'Infrequent but returning customer',
                'color': '#f59e0b'  # yellow
            }
        else:
            return {
                'segment': 'New',
                'description': 'New or one-time customer',
                'color': '#6b7280'  # gray
            }

    def _get_recommended_products(self, customer, user_role):
        """Get product recommendations based on purchase history and similar customers"""
        # Get products purchased by this customer
        customer_products = set(SaleItem.objects.filter(
            sale__customer=customer
        ).values_list('product_id', flat=True))

        # Find similar customers (customers who bought similar products)
        similar_customers = Customer.objects.filter(
            sales__items__product_id__in=customer_products
        ).exclude(id=customer.id).annotate(
            common_products=Count('sales__items__product', distinct=True)
        ).filter(common_products__gte=1).order_by('-common_products')[:5]

        # Get products frequently bought by similar customers but not by this customer
        recommended_product_ids = SaleItem.objects.filter(
            sale__customer__in=similar_customers
        ).exclude(
            product_id__in=customer_products
        ).values('product_id').annotate(
            recommendation_score=Count('sale__customer', distinct=True)
        ).order_by('-recommendation_score')[:5]

        recommended_products = []
        for item in recommended_product_ids:
            try:
                product = Product.objects.get(id=item['product_id'])
                recommended_products.append({
                    'product_id': product.id,
                    'product_name': product.name,
                    'category': product.category.name if product.category else 'Unknown',
                    'price': float(product.price),
                    'recommendation_score': item['recommendation_score']
                })
            except Product.DoesNotExist:
                continue

        return recommended_products

    def _analyze_purchase_patterns(self, customer_sales):
        """Analyze customer purchase patterns"""
        if not customer_sales.exists():
            return {}

        # Monthly spending pattern
        monthly_spending = customer_sales.annotate(
            month=F('date__month')
        ).values('month').annotate(
            total_spent=Sum('total'),
            order_count=Count('id')
        ).order_by('month')

        # Day of week pattern
        weekday_pattern = customer_sales.annotate(
            weekday=F('date__week_day')
        ).values('weekday').annotate(
            order_count=Count('id')
        ).order_by('weekday')

        # Payment method preferences
        payment_preferences = customer_sales.values('payment_method').annotate(
            count=Count('id'),
            total_amount=Sum('total')
        ).order_by('-count')

        return {
            'monthly_spending': list(monthly_spending),
            'weekday_pattern': list(weekday_pattern),
            'payment_preferences': list(payment_preferences)
        }

    def _get_seasonal_trends(self, customer_sales):
        """Analyze seasonal purchasing trends"""
        if not customer_sales.exists():
            return []

        seasonal_data = customer_sales.annotate(
            quarter=F('date__quarter')
        ).values('quarter').annotate(
            total_spent=Sum('total'),
            order_count=Count('id'),
            avg_order_value=Avg('total')
        ).order_by('quarter')

        seasons = ['Q1 (Jan-Mar)', 'Q2 (Apr-Jun)', 'Q3 (Jul-Sep)', 'Q4 (Oct-Dec)']
        seasonal_trends = []

        for item in seasonal_data:
            quarter_index = item['quarter'] - 1
            seasonal_trends.append({
                'season': seasons[quarter_index] if quarter_index < len(seasons) else f"Q{item['quarter']}",
                'total_spent': float(item['total_spent'] or 0),
                'order_count': item['order_count'],
                'avg_order_value': float(item['avg_order_value'] or 0)
            })

        return seasonal_trends

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.select_related('inventory').all()
    serializer_class = ProductSerializer
    permission_classes = [IsSalespersonOrAbove]

    def get_queryset(self):
        """
        Optionally restricts the returned products to a given category,
        by filtering against a `category` query parameter in the URL.
        """
        queryset = Product.objects.select_related('inventory').all()
        category = self.request.query_params.get('category', None)
        if category is not None and category != 'All Categories':
            queryset = queryset.filter(category__name__iexact=category)
        return queryset

    def get_permissions(self):
        """
        Instantiates and returns the list of permissions that this view requires.
        Salesperson can only view products, Manager and Admin can modify.
        """
        if self.action in ['create', 'update', 'partial_update', 'destroy', 'performance', 'recommendations']:
            permission_classes = [IsManagerOrAdminRole]
        else:
            permission_classes = [IsSalespersonOrAbove]
        return [permission() for permission in permission_classes]

    @action(detail=False, methods=['get'])
    def performance(self, request):
        """Get products categorized by performance"""
        period = request.query_params.get('period', 'last_30_days')

        try:
            analysis_service = ProductAnalysisService()
            classification = analysis_service.classify_products_by_performance(period)

            return Response(classification)

        except Exception as e:
            return Response({
                'error': 'Failed to analyze product performance',
                'details': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'])
    def recommendations(self, request):
        """Get inventory recommendations based on product performance"""
        period = request.query_params.get('period', 'last_30_days')

        try:
            analysis_service = ProductAnalysisService()
            recommendations = analysis_service.get_inventory_recommendations(period)

            # Calculate cost savings
            from .services.forecasting import ForecastingService
            forecasting_service = ForecastingService()
            cost_savings = forecasting_service.calculate_inventory_cost_savings(
                recommendations['recommendations']
            )

            return Response({
                **recommendations,
                'cost_savings': cost_savings
            })

        except Exception as e:
            return Response({
                'error': 'Failed to generate recommendations',
                'details': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def destroy(self, request, *args, **kwargs):
        """
        Override destroy method to check if product can be deleted.
        Cannot delete a product that has sales records.
        """
        product = self.get_object()

        # Check if product has sales records
        if hasattr(product, 'saleitem_set') and product.saleitem_set.exists():
            sale_count = product.saleitem_set.count()
            return Response({
                'error': 'Cannot delete product',
                'message': f'Product "{product.name}" has been sold {sale_count} time(s). Products with sales history cannot be deleted to maintain data integrity.',
                'sales_count': sale_count
            }, status=status.HTTP_400_BAD_REQUEST)

        return super().destroy(request, *args, **kwargs)

    def perform_create(self, serializer):
        """Create product and associated inventory"""
        product = serializer.save()

        # Create inventory record if inventory data is provided
        inventory_stock = self.request.data.get('inventory_stock', 0)
        reorder_level = self.request.data.get('reorder_level', 10)

        Inventory.objects.create(
            product=product,
            quantity_in_stock=inventory_stock,
            reorder_level=reorder_level
        )

    @action(detail=False, methods=['get'])
    def low_stock(self, request):
        """Get products with low stock"""
        low_stock_products = Product.objects.filter(
            inventory__quantity_in_stock__lte=F('inventory__reorder_level')
        )
        serializer = self.get_serializer(low_stock_products, many=True)
        return Response(serializer.data)

class SaleViewSet(viewsets.ModelViewSet):
    queryset = Sale.objects.select_related('customer', 'employee').prefetch_related('items__product').all()
    serializer_class = SaleSerializer
    permission_classes = [IsSalespersonOrAbove]

    def create(self, request, *args, **kwargs):
        """Create a sale and automatically update inventory"""
        with transaction.atomic():
            # Calculate total from items before creating sale
            items_data = request.data.get('items', [])
            print(f"DEBUG: Items data: {items_data}")

            subtotal = sum(
                float(item.get('price', 0)) * int(item.get('quantity', 0))
                for item in items_data
            )
            vat_amount = subtotal * 0.15  # 15% VAT
            total = subtotal + vat_amount

            print(f"DEBUG: Calculated - Subtotal: {subtotal}, VAT: {vat_amount}, Total: {total}")

            # Create the sale with calculated total
            sale_data = request.data.copy()
            sale_data['total'] = total

            print(f"DEBUG: Sale data before serializer: {sale_data}")

            serializer = self.get_serializer(data=sale_data)
            serializer.is_valid(raise_exception=True)

            print(f"DEBUG: Serializer validated data: {serializer.validated_data}")

            sale = serializer.save()

            # Process sale items and update inventory
            for item_data in items_data:
                product_id = item_data.get('product')
                quantity = int(item_data.get('quantity', 0))
                price = float(item_data.get('price', 0))

                # Create sale item
                product = Product.objects.get(id=product_id)
                SaleItem.objects.create(
                    sale=sale,
                    product=product,
                    quantity=quantity,
                    price=price
                )

                # Update inventory
                try:
                    inventory = product.inventory
                    if inventory.quantity_in_stock >= quantity:
                        inventory.quantity_in_stock -= quantity
                        inventory.save()

                        # Check if stock is low and notify managers
                        if inventory.quantity_in_stock <= inventory.reorder_level:
                            notify_managers_of_low_stock(product, inventory.quantity_in_stock)
                    else:
                        return Response({
                            'error': f'Insufficient stock for {product.name}. Available: {inventory.quantity_in_stock}, Requested: {quantity}'
                        }, status=status.HTTP_400_BAD_REQUEST)
                except Inventory.DoesNotExist:
                    return Response({
                        'error': f'No inventory record found for {product.name}'
                    }, status=status.HTTP_400_BAD_REQUEST)

            # Calculate VAT totals after all items are created
            sale.calculate_vat_totals()
            sale.save()

            # Notify managers of the new sale
            notify_managers_of_sale(sale)

            # Return updated sale data with VAT calculations
            updated_serializer = self.get_serializer(sale)
            headers = self.get_success_headers(updated_serializer.data)
            return Response(updated_serializer.data, status=status.HTTP_201_CREATED, headers=headers)

    @action(detail=False, methods=['get'])
    def low_stock_alerts(self, request):
        """Get products that need restocking"""
        # Get category filter parameter
        category_filter = request.query_params.get('category', None)

        low_stock_queryset = Product.objects.filter(
            inventory__quantity_in_stock__lte=F('inventory__reorder_level')
        ).select_related('inventory')

        # Apply category filter if provided
        if category_filter and category_filter != 'All Categories':
            low_stock_queryset = low_stock_queryset.filter(category__name__iexact=category_filter)

        alerts = []
        for product in low_stock_queryset:
            alerts.append({
                'id': product.id,
                'name': product.name,
                'current_stock': product.inventory.quantity_in_stock,
                'reorder_level': product.inventory.reorder_level,
                'category': product.category.name if product.category else 'Unknown',
                'unit': product.unit,
                'price': float(product.price),
                'status': 'critical' if product.inventory.quantity_in_stock == 0 else 'low'
            })

        return Response({
            'alerts': alerts,
            'count': len(alerts)
        })

class SaleItemViewSet(viewsets.ModelViewSet):
    queryset = SaleItem.objects.select_related('sale', 'product').all()
    serializer_class = SaleItemSerializer
    permission_classes = [IsSalespersonOrAbove]

    def get_queryset(self):
        """
        Optionally restricts the returned sale items to a given product,
        by filtering against a `product` query parameter in the URL.
        """
        queryset = SaleItem.objects.select_related('sale', 'product').all()
        product_id = self.request.query_params.get('product', None)
        if product_id is not None:
            queryset = queryset.filter(product_id=product_id)
        return queryset

class InventoryViewSet(viewsets.ModelViewSet):
    queryset = Inventory.objects.select_related('product').all()
    serializer_class = InventorySerializer
    permission_classes = [IsSalespersonOrAbove]

    def get_permissions(self):
        """
        Instantiates and returns the list of permissions that this view requires.
        Salesperson can only view inventory, Manager and Admin can modify.
        """
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            permission_classes = [IsManagerOrAdminRole]
        else:
            permission_classes = [IsSalespersonOrAbove]
        return [permission() for permission in permission_classes]

class ForecastViewSet(viewsets.ModelViewSet):
    queryset = Forecast.objects.select_related('product', 'created_by').all()
    serializer_class = ForecastSerializer
    permission_classes = [IsSalespersonOrAbove]

    def get_permissions(self):
        """
        Instantiates and returns the list of permissions that this view requires.
        Salesperson can only view forecasts, Manager and Admin can generate/modify.
        """
        if self.action in ['create', 'update', 'partial_update', 'destroy', 'generate_forecast', 'auto_generate']:
            permission_classes = [IsManagerOrAdminRole]
        else:
            permission_classes = [IsSalespersonOrAbove]
        return [permission() for permission in permission_classes]

    @action(detail=False, methods=['post'])
    def generate_forecast(self, request):
        """Generate forecasts for a specific product using various models"""
        from .services.forecasting import ForecastingService

        serializer = ForecastGenerationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            forecasting_service = ForecastingService()
            forecasts = forecasting_service.generate_forecast(
                product_id=serializer.validated_data['product_id'],
                periods=serializer.validated_data['periods'],
                period_type=serializer.validated_data['period_type'],
                model_type=serializer.validated_data['model_type'],
                user=request.user
            )

            forecast_serializer = ForecastSerializer(forecasts, many=True)
            return Response({
                'message': f'Successfully generated {len(forecasts)} forecasts',
                'forecasts': forecast_serializer.data
            }, status=status.HTTP_201_CREATED)

        except ValueError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'error': 'An error occurred while generating forecasts'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'])
    def by_product(self, request):
        """Get forecasts for a specific product"""
        product_id = request.query_params.get('product_id')
        if not product_id:
            return Response({
                'error': 'product_id parameter is required'
            }, status=status.HTTP_400_BAD_REQUEST)

        forecasts = self.queryset.filter(product_id=product_id).order_by('-created_at')
        serializer = self.get_serializer(forecasts, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def accuracy_report(self, request):
        """Get forecast accuracy report"""
        from .services.forecasting import ForecastingService

        # Get forecasts that can be evaluated (past forecast dates)
        evaluable_forecasts = self.queryset.filter(
            forecast_date__lt=timezone.now().date(),
            accuracy__isnull=True
        )

        forecasting_service = ForecastingService()
        accuracy_results = []

        for forecast in evaluable_forecasts:
            accuracy = forecasting_service.calculate_forecast_accuracy(forecast.id)
            if accuracy is not None:
                accuracy_results.append({
                    'forecast_id': forecast.id,
                    'product_name': forecast.product.name,
                    'forecast_date': forecast.forecast_date,
                    'model_used': forecast.model_used,
                    'accuracy': accuracy
                })

        # Get overall accuracy statistics
        accurate_forecasts = Forecast.objects.filter(accuracy__isnull=False)
        if accurate_forecasts.exists():
            avg_accuracy = accurate_forecasts.aggregate(
                avg_accuracy=Avg('accuracy')
            )['avg_accuracy']

            model_accuracy = accurate_forecasts.values('model_used').annotate(
                avg_accuracy=Avg('accuracy'),
                count=Count('id')
            )
        else:
            avg_accuracy = None
            model_accuracy = []

        return Response({
            'newly_calculated': accuracy_results,
            'overall_stats': {
                'average_accuracy': avg_accuracy,
                'model_performance': list(model_accuracy)
            }
        })

    @action(detail=False, methods=['get'], url_path='dashboard/(?P<product_id>[^/.]+)')
    def dashboard(self, request, product_id=None):
        """Get forecast dashboard data for a specific product"""
        from datetime import datetime, timedelta
        from django.db.models import Avg, Min, Max
        from django.utils import timezone

        if not product_id:
            return Response({
                'error': 'product_id is required'
            }, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Get the product and its inventory
            product = Product.objects.select_related('inventory').get(id=product_id)
        except Product.DoesNotExist:
            return Response({
                'error': 'Product not found'
            }, status=status.HTTP_404_NOT_FOUND)

        # Get current date and calculate 2 months ahead
        current_date = timezone.now().date()
        end_date = current_date + timedelta(days=60)  # Approximately 2 months

        # Get recent forecasts for the next 2 months
        recent_forecasts = Forecast.objects.filter(
            product=product,
            forecast_date__gte=current_date,
            forecast_date__lte=end_date,
            period_type='monthly'
        ).order_by('forecast_date')[:8]  # Get up to 8 data points

        # If no recent forecasts, try to get the most recent ones
        if not recent_forecasts.exists():
            recent_forecasts = Forecast.objects.filter(
                product=product,
                period_type='monthly'
            ).order_by('-created_at')[:6]

        # Prepare forecast data
        forecast_data = []
        for forecast in recent_forecasts:
            forecast_data.append({
                'date': forecast.forecast_date.strftime('%Y-%m-%d'),
                'predicted_quantity': forecast.predicted_quantity,
                'confidence_lower': forecast.confidence_lower or forecast.predicted_quantity - 10,
                'confidence_upper': forecast.confidence_upper or forecast.predicted_quantity + 10
            })

        # Calculate summary statistics
        if recent_forecasts.exists():
            stats = recent_forecasts.aggregate(
                min_quantity=Min('predicted_quantity'),
                max_quantity=Max('predicted_quantity'),
                avg_quantity=Avg('predicted_quantity')
            )

            best_case = stats['max_quantity'] or 0
            worst_case = stats['min_quantity'] or 0
            average_case = round(stats['avg_quantity'] or 0, 1)

            # Get confidence level from most recent forecast
            latest_forecast = recent_forecasts.first()
            confidence_level = latest_forecast.confidence_level if latest_forecast else 0.95
        else:
            best_case = worst_case = average_case = 0
            confidence_level = 0.95

        # Get current inventory
        current_stock = 0
        if hasattr(product, 'inventory'):
            current_stock = product.inventory.quantity_in_stock
            reorder_level = product.inventory.reorder_level
        else:
            reorder_level = 10  # Default reorder level

        # Determine reorder alert
        show_alert = current_stock < max(average_case, reorder_level)
        alert_message = ""
        if show_alert:
            if current_stock < reorder_level:
                alert_message = f"Inventory ({current_stock}) below reorder level ({reorder_level})"
            else:
                alert_message = f"Inventory ({current_stock}) below average forecasted demand ({average_case})"

        return Response({
            'product': {
                'id': product.id,
                'name': product.name,
                'current_stock': current_stock
            },
            'forecast_data': forecast_data,
            'summary': {
                'best_case': best_case,
                'average_case': average_case,
                'worst_case': worst_case,
                'confidence_level': confidence_level
            },
            'reorder_alert': {
                'show_alert': show_alert,
                'message': alert_message
            }
        })

    @action(detail=False, methods=['get'])
    def dashboard_summary(self, request):
        """Get forecast summary for dashboard"""
        recent_forecasts = self.queryset.filter(
            created_at__gte=timezone.now() - timedelta(days=30)
        ).count()

        upcoming_forecasts = self.queryset.filter(
            forecast_date__gte=timezone.now().date(),
            forecast_date__lte=timezone.now().date() + timedelta(days=30)
        )

        total_predicted_revenue = upcoming_forecasts.aggregate(
            total=Sum('predicted_revenue')
        )['total'] or 0

        # Top forecasted products
        top_products = upcoming_forecasts.values(
            'product__name', 'product__category'
        ).annotate(
            total_predicted=Sum('predicted_quantity')
        ).order_by('-total_predicted')[:5]

        return Response({
            'recent_forecasts_count': recent_forecasts,
            'upcoming_forecasts_count': upcoming_forecasts.count(),
            'total_predicted_revenue': total_predicted_revenue,
            'top_forecasted_products': list(top_products)
        })

    @action(detail=False, methods=['post'])
    def auto_generate(self, request):
        """Automatically generate forecasts for products based on performance"""
        from .services.forecasting import ForecastingService

        period = request.data.get('period', 'last_30_days')

        try:
            forecasting_service = ForecastingService()
            results = forecasting_service.auto_generate_forecasts_by_performance(
                period=period,
                user=request.user
            )

            return Response({
                'message': f'Successfully generated {results["total_forecasts_generated"]} forecasts',
                'results': results
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({
                'error': 'Failed to auto-generate forecasts',
                'details': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class UserViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserWithRoleSerializer
    permission_classes = [IsManagerOrAdminRole]

@api_view(['GET'])
@permission_classes([IsSalespersonOrAbove])
def dashboard_stats(request):
    """Get comprehensive dashboard statistics based on user role"""
    from datetime import datetime, timedelta
    import traceback

    try:
        # Get user role
        user_role = 'salesperson'  # default
        try:
            profile = request.user.profile
            if profile.role:
                user_role = profile.role.name
        except:
            pass

        # Get category filter parameter
        category_filter = request.query_params.get('category', None)

        # Apply category filter to base querysets
        products_queryset = Product.objects.all()
        inventory_queryset = Inventory.objects.all()

        if category_filter and category_filter != 'All Categories':
            products_queryset = products_queryset.filter(category__name__iexact=category_filter)
            inventory_queryset = inventory_queryset.filter(product__category__name__iexact=category_filter)

        # For sales, we need to calculate differently when filtering by category
        if category_filter and category_filter != 'All Categories':
            # Get sales that contain at least one item from the selected category
            sales_queryset = Sale.objects.filter(items__product__category__name__iexact=category_filter).distinct()
            # Calculate revenue only from items in the selected category
            category_revenue = SaleItem.objects.filter(
                product__category__name__iexact=category_filter
            ).aggregate(
                total=Sum(F('quantity') * F('price'))
            )['total'] or 0
        else:
            sales_queryset = Sale.objects.all()
            category_revenue = None

        # Basic counts - always available
        total_sales = sales_queryset.count()
        # Use category-specific revenue if filtering, otherwise use total revenue
        total_revenue = category_revenue if category_revenue is not None else (sales_queryset.aggregate(Sum('total'))['total__sum'] or 0)

        # Safer low stock count - only count products with inventory
        low_stock_count = products_queryset.filter(
            inventory__isnull=False,
            inventory__quantity_in_stock__lte=F('inventory__reorder_level')
        ).count()

        # Recent sales (last 30 days)
        thirty_days_ago = datetime.now() - timedelta(days=30)
        recent_sales = sales_queryset.filter(date__gte=thirty_days_ago).count()

        # Calculate recent revenue based on category filter
        if category_filter and category_filter != 'All Categories':
            recent_revenue = SaleItem.objects.filter(
                product__category__name__iexact=category_filter,
                sale__date__gte=thirty_days_ago
            ).aggregate(
                total=Sum(F('quantity') * F('price'))
            )['total'] or 0
        else:
            recent_revenue = sales_queryset.filter(date__gte=thirty_days_ago).aggregate(
                Sum('total')
            )['total__sum'] or 0

        # Role-based data
        response_data = {
            'total_sales': total_sales,
            'total_revenue': float(total_revenue),
            'low_stock_count': low_stock_count,
            'recent_sales_30_days': recent_sales,
            'recent_revenue_30_days': float(recent_revenue),
            'user_role': user_role,
        }

        # Add role-specific metrics
        if user_role in ['admin', 'salesperson']:
            # Admin and Salesperson can see all metrics
            total_customers = Customer.objects.count()  # Customers are not filtered by category
            total_products = products_queryset.count()

            # Safer inventory value calculation - only include products with inventory
            total_inventory_value = products_queryset.filter(
                inventory__isnull=False
            ).aggregate(
                total_value=Sum(F('inventory__quantity_in_stock') * F('cost'))
            )['total_value'] or 0

            response_data.update({
                'total_customers': total_customers,
                'total_products': total_products,
                'total_inventory_value': float(total_inventory_value),
            })

        # Get low stock alerts for all roles (filtered by category) - only for products with inventory
        low_stock_products = products_queryset.filter(
            inventory__isnull=False,
            inventory__quantity_in_stock__lte=F('inventory__reorder_level')
        ).select_related('inventory')

        # Get out of stock count (filtered by category) - only for products with inventory
        out_of_stock_count = products_queryset.filter(
            inventory__isnull=False,
            inventory__quantity_in_stock=0
        ).count()
        response_data['out_of_stock_count'] = out_of_stock_count

        low_stock_alerts = []
        for product in low_stock_products:
            if hasattr(product, 'inventory') and product.inventory:
                low_stock_alerts.append({
                    'id': product.id,
                    'name': product.name,
                    'current_stock': product.inventory.quantity_in_stock,
                    'reorder_level': product.inventory.reorder_level,
                    'status': 'critical' if product.inventory.quantity_in_stock == 0 else 'low'
                })

        response_data['low_stock_alerts'] = low_stock_alerts

        return Response(response_data)

    except Exception as e:
        # Log the full error for debugging
        print(f"Dashboard stats error: {str(e)}")
        print(f"Traceback: {traceback.format_exc()}")

        # Return a basic error response
        return Response({
            'error': 'Internal server error',
            'message': str(e),
            'user_role': 'salesperson',
            'total_sales': 0,
            'total_revenue': 0,
            'low_stock_count': 0,
            'recent_sales_30_days': 0,
            'recent_revenue_30_days': 0,
            'total_customers': 0,
            'total_products': 0,
            'total_inventory_value': 0,
            'out_of_stock_count': 0,
            'low_stock_alerts': []
        }, status=500)


@api_view(['GET'])
@permission_classes([IsManagerOrAdminRole])
def active_users_data(request):
    """Get active users data for admin dashboard"""
    from datetime import datetime, timedelta
    from django.utils import timezone
    import logging

    logger = logging.getLogger(__name__)

    # Define what constitutes an "active" user (logged in within last 30 days)
    now = timezone.now()
    thirty_days_ago = now - timedelta(days=30)
    seven_days_ago = now - timedelta(days=7)
    one_day_ago = now - timedelta(days=1)

    logger.info(f"Active users query - Now: {now}")
    logger.info(f"Active users query - 30 days ago: {thirty_days_ago}")
    logger.info(f"Active users query - 7 days ago: {seven_days_ago}")
    logger.info(f"Active users query - 1 day ago: {one_day_ago}")

    # Get all users with their profiles and last login info
    all_users = User.objects.select_related('profile', 'profile__role').all()

    # Debug: Log all users and their last_login values
    logger.info("=== DEBUG: All users and their last_login values ===")
    for user in all_users:
        logger.info(f"User: {user.username}, last_login: {user.last_login}, is_active: {user.is_active}")

    # Calculate active users statistics
    total_users = all_users.count()

    # Debug queries with detailed logging
    users_with_login_30_days = all_users.filter(last_login__gte=thirty_days_ago)
    users_with_login_7_days = all_users.filter(last_login__gte=seven_days_ago)
    users_with_login_24_hours = all_users.filter(last_login__gte=one_day_ago)

    active_last_30_days = users_with_login_30_days.count()
    active_last_7_days = users_with_login_7_days.count()
    active_last_24_hours = users_with_login_24_hours.count()

    logger.info(f"Total users: {total_users}")
    logger.info(f"Active last 30 days: {active_last_30_days}")
    logger.info(f"Active last 7 days: {active_last_7_days}")
    logger.info(f"Active last 24 hours: {active_last_24_hours}")

    # Debug: Show which users are counted as active
    logger.info("=== Users active in last 30 days ===")
    for user in users_with_login_30_days:
        logger.info(f"Active user: {user.username}, last_login: {user.last_login}")

    # Debug: Check for users with null last_login
    users_with_null_login = all_users.filter(last_login__isnull=True)
    logger.info(f"Users with null last_login: {users_with_null_login.count()}")
    for user in users_with_null_login:
        logger.info(f"Null login user: {user.username}, date_joined: {user.date_joined}")

    # Get users by role with better error handling
    users_by_role = {}
    for user in all_users:
        try:
            role_name = user.profile.role.name if user.profile and user.profile.role else 'No Role'
        except Exception as e:
            logger.warning(f"Error getting role for user {user.username}: {e}")
            role_name = 'No Role'

        if role_name not in users_by_role:
            users_by_role[role_name] = {
                'total': 0,
                'active_30_days': 0,
                'active_7_days': 0,
                'active_24_hours': 0
            }

        users_by_role[role_name]['total'] += 1

        # Handle timezone-aware comparisons properly
        try:
            if user.last_login:
                # Ensure both datetimes are timezone-aware for comparison
                user_last_login = user.last_login
                if timezone.is_naive(user_last_login):
                    user_last_login = timezone.make_aware(user_last_login)

                if user_last_login >= thirty_days_ago:
                    users_by_role[role_name]['active_30_days'] += 1
                if user_last_login >= seven_days_ago:
                    users_by_role[role_name]['active_7_days'] += 1
                if user_last_login >= one_day_ago:
                    users_by_role[role_name]['active_24_hours'] += 1
        except Exception as e:
            logger.warning(f"Error processing last_login for user {user.username}: {e}")

    # Get recent user activity (users who logged in recently)
    recent_active_users = []
    for user in all_users.filter(last_login__gte=seven_days_ago).order_by('-last_login')[:10]:
        try:
            role_name = user.profile.role.name if user.profile and user.profile.role else 'No Role'
            role_display = user.profile.role.display_name if user.profile and user.profile.role else 'No Role'
        except:
            role_name = 'No Role'
            role_display = 'No Role'

        recent_active_users.append({
            'id': user.id,
            'username': user.username,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'email': user.email,
            'role': role_name,
            'role_display': role_display,
            'last_login': user.last_login.isoformat() if user.last_login else None,
            'is_active': user.is_active
        })

    # Final debug summary
    logger.info("=== FINAL SUMMARY ===")
    logger.info(f"Returning data - Total: {total_users}, 30d: {active_last_30_days}, 7d: {active_last_7_days}, 24h: {active_last_24_hours}")

    response_data = {
        'total_users': total_users,
        'active_last_30_days': active_last_30_days,
        'active_last_7_days': active_last_7_days,
        'active_last_24_hours': active_last_24_hours,
        'users_by_role': users_by_role,
        'recent_active_users': recent_active_users,
        'activity_percentage': round((active_last_30_days / total_users * 100) if total_users > 0 else 0, 1),
        'debug_info': {
            'query_time': now.isoformat(),
            'timezone': str(timezone.get_current_timezone()),
            'users_with_null_login': users_with_null_login.count(),
            'time_ranges': {
                'now': now.isoformat(),
                'thirty_days_ago': thirty_days_ago.isoformat(),
                'seven_days_ago': seven_days_ago.isoformat(),
                'one_day_ago': one_day_ago.isoformat()
            }
        }
    }

    return Response(response_data)


@api_view(['GET'])
@permission_classes([IsManagerOrAdminRole])
def analytics_data(request):
    """Get detailed analytics data for managers and admins"""
    from datetime import datetime, timedelta
    from django.db.models import Count, Avg
    from django.db.models.functions import TruncMonth, TruncDate
    from collections import defaultdict
    import calendar

    # Get category filter parameter
    category_filter = request.query_params.get('category', None)

    # Apply category filter to base querysets
    sales_queryset = Sale.objects.all()
    if category_filter and category_filter != 'All Categories':
        sales_queryset = sales_queryset.filter(items__product__category__name__iexact=category_filter).distinct()

    # Monthly sales trend (last 6 months)
    six_months_ago = datetime.now() - timedelta(days=180)
    monthly_sales = sales_queryset.filter(date__gte=six_months_ago).annotate(
        month=TruncMonth('date')
    ).values('month').annotate(
        total_sales=Count('id'),
        total_revenue=Sum('total')
    ).order_by('month')

    # Convert month to string format for frontend
    monthly_sales_formatted = []
    for item in monthly_sales:
        monthly_sales_formatted.append({
            'month': item['month'].strftime('%Y-%m'),
            'total_sales': item['total_sales'],
            'total_revenue': float(item['total_revenue'] or 0)
        })

    # Daily sales data (last 30 days)
    thirty_days_ago = datetime.now() - timedelta(days=30)
    daily_sales = sales_queryset.filter(date__gte=thirty_days_ago).annotate(
        day=TruncDate('date')
    ).values('day').annotate(
        total_sales=Count('id'),
        total_revenue=Sum('total')
    ).order_by('day')

    # Convert day to string format for frontend
    daily_sales_formatted = []
    for item in daily_sales:
        daily_sales_formatted.append({
            'day': item['day'].strftime('%Y-%m-%d'),
            'total_sales': item['total_sales'],
            'total_revenue': float(item['total_revenue'] or 0)
        })

    # Top selling products (by quantity sold)
    top_products_queryset = SaleItem.objects.values('product__name')
    if category_filter and category_filter != 'All Categories':
        top_products_queryset = top_products_queryset.filter(product__category__iexact=category_filter)

    top_products = top_products_queryset.annotate(
        total_quantity=Sum('quantity'),
        total_revenue=Sum(F('quantity') * F('price'))
    ).order_by('-total_quantity')[:10]

    # Convert to list with proper formatting
    top_products_formatted = []
    for item in top_products:
        top_products_formatted.append({
            'product__name': item['product__name'],
            'total_quantity': item['total_quantity'],
            'total_revenue': float(item['total_revenue'] or 0)
        })

    # Sales by payment method
    payment_methods = sales_queryset.values('payment_method').annotate(
        count=Count('id'),
        total_revenue=Sum('total')
    ).order_by('-count')

    # Convert to list with proper formatting
    payment_methods_formatted = []
    for item in payment_methods:
        payment_methods_formatted.append({
            'payment_method': item['payment_method'],
            'count': item['count'],
            'total_revenue': float(item['total_revenue'] or 0)
        })

    # Customer segment performance (by total purchases)
    customer_segments = sales_queryset.values('customer__name').annotate(
        total_purchases=Count('id'),
        total_spent=Sum('total')
    ).order_by('-total_spent')[:10]

    # Convert to list with proper formatting
    customer_segments_formatted = []
    for item in customer_segments:
        customer_segments_formatted.append({
            'customer__name': item['customer__name'],
            'total_purchases': item['total_purchases'],
            'total_spent': float(item['total_spent'] or 0)
        })

    # Average order value trends (last 6 months)
    aov_trends = sales_queryset.filter(date__gte=six_months_ago).annotate(
        month=TruncMonth('date')
    ).values('month').annotate(
        avg_order_value=Avg('total'),
        order_count=Count('id')
    ).order_by('month')

    # Convert to list with proper formatting
    aov_trends_formatted = []
    for item in aov_trends:
        aov_trends_formatted.append({
            'month': item['month'].strftime('%Y-%m'),
            'avg_order_value': float(item['avg_order_value'] or 0),
            'order_count': item['order_count']
        })

    return Response({
        'monthly_sales_trend': monthly_sales_formatted,
        'daily_sales_data': daily_sales_formatted,
        'top_selling_products': top_products_formatted,
        'sales_by_payment_method': payment_methods_formatted,
        'customer_segment_performance': customer_segments_formatted,
        'average_order_value_trends': aov_trends_formatted,
    })


@api_view(['GET'])
@permission_classes([IsSalespersonOrAbove])
def low_stock_alerts_endpoint(request):
    """Get products that need restocking (standalone endpoint)"""
    # Get category filter parameter
    category_filter = request.query_params.get('category', None)

    low_stock_queryset = Product.objects.filter(
        inventory__quantity_in_stock__lte=F('inventory__reorder_level')
    ).select_related('inventory', 'category')

    # Apply category filter if provided
    if category_filter and category_filter != 'All Categories':
        low_stock_queryset = low_stock_queryset.filter(category__name__iexact=category_filter)

    alerts = []
    for product in low_stock_queryset:
        alerts.append({
            'id': product.id,
            'name': product.name,
            'current_stock': product.inventory.quantity_in_stock,
            'reorder_level': product.inventory.reorder_level,
            'category': product.category.name if product.category else 'Unknown',
            'unit': product.unit,
            'price': float(product.price),
            'status': 'critical' if product.inventory.quantity_in_stock == 0 else 'low'
        })

    return Response({
        'alerts': alerts,
        'count': len(alerts)
    })


@api_view(['GET'])
@permission_classes([IsSalespersonOrAbove])
def out_of_stock_products(request):
    """Get products that are completely out of stock"""
    # Get category filter parameter
    category_filter = request.query_params.get('category', None)

    out_of_stock_queryset = Product.objects.filter(
        inventory__quantity_in_stock=0
    ).select_related('inventory')

    # Apply category filter if provided
    if category_filter and category_filter != 'All Categories':
        out_of_stock_queryset = out_of_stock_queryset.filter(category__name__iexact=category_filter)

    products_data = []
    for product in out_of_stock_queryset:
        products_data.append({
            'id': product.id,
            'name': product.name,
            'category': product.category.name if product.category else 'Unknown',
            'unit': product.unit,
            'price': float(product.price),
            'cost': float(product.cost),
            'reorder_level': product.inventory.reorder_level,
            'current_stock': product.inventory.quantity_in_stock,
            'last_updated': product.inventory.last_updated.isoformat() if product.inventory.last_updated else None
        })

    return Response({
        'products': products_data,
        'count': len(products_data)
    })


# ========================================
# REPORTING API ENDPOINTS
# ========================================

@api_view(['GET'])
@permission_classes([IsManagerOrSalespersonRole])
def sales_performance_report(request):
    """Get sales performance report with role-based access (managers and salespersons only, no admins)"""
    # Get user role
    user_role = 'salesperson'  # default
    try:
        profile = request.user.profile
        if profile.role:
            user_role = profile.role.name
    except:
        pass

    # Get query parameters
    period = request.query_params.get('period', 'monthly')
    start_date = request.query_params.get('start_date')
    end_date = request.query_params.get('end_date')

    # Parse dates if provided
    if start_date:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        except ValueError:
            return Response({
                'error': 'Invalid start_date format. Use YYYY-MM-DD'
            }, status=status.HTTP_400_BAD_REQUEST)

    if end_date:
        try:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response({
                'error': 'Invalid end_date format. Use YYYY-MM-DD'
            }, status=status.HTTP_400_BAD_REQUEST)

    try:
        report_data = ReportService.get_sales_performance_report(
            period=period,
            start_date=start_date,
            end_date=end_date,
            user_role=user_role
        )
        return Response(report_data)
    except Exception as e:
        return Response({
            'error': 'Failed to generate sales performance report',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsManagerRole])
def sales_rep_performance_report(request):
    """Get sales representative performance report (managers only, no admins)"""
    import logging
    logger = logging.getLogger(__name__)

    # Get user role
    user_role = 'manager'  # default for this endpoint
    try:
        profile = request.user.profile
        if profile.role:
            user_role = profile.role.name
            logger.info(f"User {request.user.username} with role {user_role} requesting sales rep performance report")
    except Exception as e:
        logger.warning(f"Could not determine user role for {request.user.username}: {str(e)}")

    # Get query parameters
    start_date = request.query_params.get('start_date')
    end_date = request.query_params.get('end_date')

    # Parse dates if provided
    if start_date:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        except ValueError:
            return Response({
                'error': 'Invalid start_date format. Use YYYY-MM-DD'
            }, status=status.HTTP_400_BAD_REQUEST)

    if end_date:
        try:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response({
                'error': 'Invalid end_date format. Use YYYY-MM-DD'
            }, status=status.HTTP_400_BAD_REQUEST)

    try:
        logger.info(f"Generating sales rep performance report for date range: {start_date} to {end_date}")
        report_data = ReportService.get_sales_rep_performance_report(
            start_date=start_date,
            end_date=end_date,
            user_role=user_role
        )

        if 'error' in report_data:
            logger.error(f"Error in report data: {report_data['error']}")
            return Response(report_data, status=status.HTTP_403_FORBIDDEN)

        logger.info(f"Successfully generated sales rep performance report with {len(report_data.get('sales_rep_performance', []))} reps")
        return Response(report_data)
    except Exception as e:
        logger.error(f"Exception generating sales rep performance report: {str(e)}")
        return Response({
            'error': 'Failed to generate sales rep performance report',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsManagerRole])
def financial_report(request):
    """Get financial reports (managers only, no admins)"""
    # Get user role
    user_role = 'manager'  # default for this endpoint
    try:
        profile = request.user.profile
        if profile.role:
            user_role = profile.role.name
    except:
        pass

    # Get query parameters
    report_type = request.query_params.get('type', 'profit_margin')
    start_date = request.query_params.get('start_date')
    end_date = request.query_params.get('end_date')

    # Parse dates if provided
    if start_date:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        except ValueError:
            return Response({
                'error': 'Invalid start_date format. Use YYYY-MM-DD'
            }, status=status.HTTP_400_BAD_REQUEST)

    if end_date:
        try:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response({
                'error': 'Invalid end_date format. Use YYYY-MM-DD'
            }, status=status.HTTP_400_BAD_REQUEST)

    try:
        # Get additional parameters
        period = request.query_params.get('period', 'monthly')
        limit = int(request.query_params.get('limit', 10))
        search_query = request.query_params.get('search', '').strip() or None

        if report_type in ['profit_margin', 'cash_flow']:
            # Use existing method for backward compatibility
            report_data = ReportService.get_financial_report(
                report_type=report_type,
                start_date=start_date,
                end_date=end_date,
                user_role=user_role,
                limit=limit,
                search_query=search_query
            )
        elif report_type == 'profit_loss':
            # Use new comprehensive P&L report
            report_data = ReportService.get_profit_loss_report(
                period=period,
                start_date=start_date,
                end_date=end_date,
                user_role=user_role
            )
        elif report_type == 'cash_flow_comprehensive':
            # Use new comprehensive cash flow report
            report_data = ReportService.get_cash_flow_report(
                period=period,
                start_date=start_date,
                end_date=end_date,
                user_role=user_role
            )
        else:
            return Response({
                'error': 'Invalid report type. Choose from: profit_margin, cash_flow, profit_loss, cash_flow_comprehensive'
            }, status=status.HTTP_400_BAD_REQUEST)

        if 'error' in report_data:
            return Response(report_data, status=status.HTTP_403_FORBIDDEN)

        return Response(report_data)
    except Exception as e:
        return Response({
            'error': 'Failed to generate financial report',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsManagerRole])
def detailed_report(request):
    """Get detailed product-level sales report (managers and admins only)"""
    # Get user role
    user_role = 'manager'  # default for this endpoint
    try:
        profile = request.user.profile
        if profile.role:
            user_role = profile.role.name
    except:
        pass

    # Get query parameters
    start_date = request.query_params.get('start_date')
    end_date = request.query_params.get('end_date')

    # Parse dates if provided
    if start_date:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        except ValueError:
            return Response({
                'error': 'Invalid start_date format. Use YYYY-MM-DD'
            }, status=status.HTTP_400_BAD_REQUEST)

    if end_date:
        try:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response({
                'error': 'Invalid end_date format. Use YYYY-MM-DD'
            }, status=status.HTTP_400_BAD_REQUEST)

    try:
        report_data = ReportService.get_detailed_report(
            start_date=start_date,
            end_date=end_date,
            user_role=user_role
        )

        if 'error' in report_data:
            return Response(report_data, status=status.HTTP_403_FORBIDDEN)

        return Response(report_data)
    except Exception as e:
        return Response({
            'error': 'Failed to generate detailed report',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsManagerRole])
def export_detailed_report(request):
    """Export detailed report to Excel or CSV"""
    try:
        # Get request data
        export_format = request.data.get('format', 'csv')
        start_date = request.data.get('start_date')
        end_date = request.data.get('end_date')

        # Get user role
        user_role = 'manager'
        try:
            profile = request.user.profile
            if profile.role:
                user_role = profile.role.name
        except:
            pass

        # Parse dates if provided
        if start_date:
            try:
                start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
            except ValueError:
                return Response({
                    'error': 'Invalid start_date format. Use YYYY-MM-DD'
                }, status=status.HTTP_400_BAD_REQUEST)

        if end_date:
            try:
                end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
            except ValueError:
                return Response({
                    'error': 'Invalid end_date format. Use YYYY-MM-DD'
                }, status=status.HTTP_400_BAD_REQUEST)

        # Get report data
        report_data = ReportService.get_detailed_report(
            start_date=start_date,
            end_date=end_date,
            user_role=user_role
        )

        if 'error' in report_data:
            return Response(report_data, status=status.HTTP_403_FORBIDDEN)

        # Create filename
        date_str = f"{report_data['date_range']['start_date']}_to_{report_data['date_range']['end_date']}"

        if export_format.lower() == 'excel':
            # Create Excel file using openpyxl only
            try:
                import openpyxl
                from openpyxl.styles import Font, PatternFill
                from io import BytesIO
            except ImportError:
                return Response({
                    'error': 'Excel export requires openpyxl. Please install it: pip install openpyxl'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            try:
                # Create workbook with error handling
                wb = openpyxl.Workbook()

                # Define styles safely
                try:
                    header_font = Font(bold=True, color="FFFFFF")
                    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
                except:
                    # Fallback to basic styling if advanced styling fails
                    header_font = Font(bold=True)
                    header_fill = None

                # Create detailed report sheet
                ws_detail = wb.active
                ws_detail.title = "Detailed Report"

                # Headers for detailed report
                headers = [
                    'Product Name', 'Units Sold', 'Selling Price (per unit)',
                    'Cost (per unit)', 'Revenue', 'Cost of Goods Sold',
                    'Profit', 'Profit Margin (%)'
                ]

                # Write headers safely
                for col, header in enumerate(headers, 1):
                    try:
                        cell = ws_detail.cell(row=1, column=col, value=str(header))
                        cell.font = header_font
                        if header_fill:
                            cell.fill = header_fill
                    except Exception as e:
                        # Fallback to basic cell writing
                        ws_detail.cell(row=1, column=col, value=str(header))

                # Get and validate data
                detailed_data = []
                if isinstance(report_data, dict):
                    detailed_data = report_data.get('detailed_data', [])

                # Ensure detailed_data is a list
                if not isinstance(detailed_data, list):
                    detailed_data = []

                # Write data with comprehensive error handling
                if not detailed_data:
                    ws_detail.cell(row=2, column=1, value="No data available for the selected period")
                else:
                    for row_idx, item in enumerate(detailed_data, 2):
                        try:
                            # Convert item to safe values
                            values = [
                                str(item[0]) if len(item) > 0 else '',  # Product Name
                                float(item[1]) if len(item) > 1 and str(item[1]).replace('.', '').replace('-', '').isdigit() else 0,  # Units Sold
                                float(item[2]) if len(item) > 2 and str(item[2]).replace('.', '').replace('-', '').isdigit() else 0,  # Selling Price
                                float(item[3]) if len(item) > 3 and str(item[3]).replace('.', '').replace('-', '').isdigit() else 0,  # Cost
                                float(item[4]) if len(item) > 4 and str(item[4]).replace('.', '').replace('-', '').isdigit() else 0,  # Revenue
                                float(item[5]) if len(item) > 5 and str(item[5]).replace('.', '').replace('-', '').isdigit() else 0,  # COGS
                                float(item[6]) if len(item) > 6 and str(item[6]).replace('.', '').replace('-', '').isdigit() else 0,  # Profit
                                float(item[7]) if len(item) > 7 and str(item[7]).replace('.', '').replace('-', '').isdigit() else 0   # Profit Margin
                            ]

                            # Write each value safely
                            for col_idx, value in enumerate(values, 1):
                                try:
                                    ws_detail.cell(row=row_idx, column=col_idx, value=value)
                                except:
                                    # Fallback to string representation
                                    ws_detail.cell(row=row_idx, column=col_idx, value=str(value))

                        except Exception as e:
                            # If all else fails, write error message
                            try:
                                ws_detail.cell(row=row_idx, column=1, value=f"Error processing row {row_idx-1}")
                            except:
                                pass  # Skip this row entirely if we can't even write an error message

                # Create summary sheet safely
                try:
                    ws_summary = wb.create_sheet("Summary")
                except:
                    # If we can't create a new sheet, use the active one
                    ws_summary = wb.active

                # Summary headers
                summary_headers = [
                    'Total Products', 'Total Revenue', 'Total Cost of Goods Sold',
                    'Total Profit', 'Overall Profit Margin (%)'
                ]

                # Write summary headers safely
                for col, header in enumerate(summary_headers, 1):
                    try:
                        cell = ws_summary.cell(row=1, column=col, value=str(header))
                        cell.font = header_font
                        if header_fill:
                            cell.fill = header_fill
                    except:
                        ws_summary.cell(row=1, column=col, value=str(header))

                # Get and validate summary data
                summary = []
                if isinstance(report_data, dict):
                    summary_data = report_data.get('summary', [])
                    if isinstance(summary_data, (list, tuple)):
                        summary = summary_data
                    elif isinstance(summary_data, dict):
                        # Convert dict to list format
                        summary = [
                            summary_data.get('total_products', 0),
                            summary_data.get('total_revenue', 0),
                            summary_data.get('total_cogs', 0),
                            summary_data.get('total_profit', 0),
                            summary_data.get('profit_margin_percent', 0)
                        ]

                # Write summary data safely
                if len(summary) >= 5:
                    summary_values = [
                        int(summary[0]) if str(summary[0]).replace('-', '').isdigit() else 0,
                        float(summary[1]) if str(summary[1]).replace('.', '').replace('-', '').isdigit() else 0,
                        float(summary[2]) if str(summary[2]).replace('.', '').replace('-', '').isdigit() else 0,
                        float(summary[3]) if str(summary[3]).replace('.', '').replace('-', '').isdigit() else 0,
                        float(summary[4]) if str(summary[4]).replace('.', '').replace('-', '').isdigit() else 0
                    ]

                    for col, value in enumerate(summary_values, 1):
                        try:
                            ws_summary.cell(row=2, column=col, value=value)
                        except:
                            ws_summary.cell(row=2, column=col, value=str(value))
                else:
                    # Fallback - no summary data
                    ws_summary.cell(row=2, column=1, value="No summary data available")

                # Save to buffer with error handling
                try:
                    buffer = BytesIO()
                    wb.save(buffer)
                    buffer.seek(0)

                    # Create response
                    response = HttpResponse(
                        buffer.getvalue(),
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                    )
                    response['Content-Disposition'] = f'attachment; filename="detailed_report_{date_str}.xlsx"'
                    return response

                except Exception as save_error:
                    # If saving fails, create a minimal Excel file
                    try:
                        simple_wb = openpyxl.Workbook()
                        simple_ws = simple_wb.active
                        simple_ws.title = "Export Error"
                        simple_ws['A1'] = "Export Error"
                        simple_ws['A2'] = f"Failed to export data: {str(save_error)}"
                        simple_ws['A3'] = "Please try again or contact support."

                        simple_buffer = BytesIO()
                        simple_wb.save(simple_buffer)
                        simple_buffer.seek(0)

                        response = HttpResponse(
                            simple_buffer.getvalue(),
                            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                        )
                        response['Content-Disposition'] = f'attachment; filename="export_error_{date_str}.xlsx"'
                        return response
                    except:
                        # Ultimate fallback
                        return Response({
                            'error': 'Failed to create Excel file. Please try again.'
                        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

            except Exception as e:
                # Main exception handler
                return Response({
                    'error': f'Excel export failed: {str(e)}. Please try again.'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        else:  # CSV format
            import csv
            from io import StringIO

            output = StringIO()
            writer = csv.writer(output)

            # Write headers
            writer.writerow([
                'Product Name', 'Units Sold', 'Selling Price (per unit)',
                'Cost (per unit)', 'Revenue', 'Cost of Goods Sold',
                'Profit', 'Profit Margin (%)'
            ])

            # Write data
            for item in report_data['detailed_data']:
                writer.writerow([
                    item['product_name'],
                    item['units_sold'],
                    item['selling_price_per_unit'],
                    item['cost_per_unit'],
                    item['revenue'],
                    item['cost_of_goods_sold'],
                    item['profit'],
                    item['profit_margin_percent']
                ])

            response = HttpResponse(output.getvalue(), content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="detailed_report_{date_str}.csv"'
            return response

    except Exception as e:
        return Response({
            'error': 'Failed to export detailed report',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsManagerRole])
def export_report(request):
    """Export reports in various formats (managers only, no admins)"""
    from django.http import HttpResponse
    import csv
    import json
    from io import StringIO

    # Get user role
    user_role = 'manager'  # default for this endpoint
    try:
        profile = request.user.profile
        if profile.role:
            user_role = profile.role.name
    except:
        pass

    # Get request parameters
    report_type = request.data.get('report_type', 'sales_performance')
    export_format = request.data.get('format', 'csv')
    period = request.data.get('period', 'monthly')
    start_date = request.data.get('start_date')
    end_date = request.data.get('end_date')

    # Parse dates if provided
    if start_date:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        except ValueError:
            return Response({
                'error': 'Invalid start_date format. Use YYYY-MM-DD'
            }, status=status.HTTP_400_BAD_REQUEST)

    if end_date:
        try:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response({
                'error': 'Invalid end_date format. Use YYYY-MM-DD'
            }, status=status.HTTP_400_BAD_REQUEST)

    try:
        # Get report data based on type
        if report_type == 'sales_performance':
            report_data = ReportService.get_sales_performance_report(
                period=period,
                start_date=start_date,
                end_date=end_date,
                user_role=user_role
            )
        elif report_type == 'sales_rep_performance':
            report_data = ReportService.get_sales_rep_performance_report(
                start_date=start_date,
                end_date=end_date,
                user_role=user_role
            )
        elif report_type == 'financial':
            financial_type = request.data.get('financial_type', 'profit_margin')
            report_data = ReportService.get_financial_report(
                report_type=financial_type,
                start_date=start_date,
                end_date=end_date,
                user_role=user_role
            )
        else:
            return Response({
                'error': 'Invalid report_type. Choose from: sales_performance, sales_rep_performance, financial'
            }, status=status.HTTP_400_BAD_REQUEST)

        if 'error' in report_data:
            return Response(report_data, status=status.HTTP_403_FORBIDDEN)

        # Generate export based on format
        if export_format == 'csv':
            return _export_csv(report_data, report_type)
        elif export_format == 'json':
            return _export_json(report_data, report_type)
        else:
            return Response({
                'error': 'Invalid export format. Choose from: csv, json'
            }, status=status.HTTP_400_BAD_REQUEST)

    except Exception as e:
        return Response({
            'error': 'Failed to export report',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def _export_csv(report_data, report_type):
    """Export report data as CSV"""
    from django.http import HttpResponse
    import csv
    from io import StringIO

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{report_type}_report.csv"'

    writer = csv.writer(response)

    if report_type == 'sales_performance':
        # Write sales performance data
        writer.writerow(['Period', 'Total Revenue', 'Transaction Count', 'Average Order Value'])
        for trend in report_data.get('sales_trends', []):
            writer.writerow([
                trend.get('period', ''),
                trend.get('total_revenue', 0),
                trend.get('transaction_count', 0),
                trend.get('average_order_value', 0)
            ])

        # Add category breakdown
        writer.writerow([])  # Empty row
        writer.writerow(['Category Breakdown'])
        writer.writerow(['Category', 'Total Revenue', 'Total Quantity', 'Transaction Count'])
        for category in report_data.get('category_breakdown', []):
            writer.writerow([
                category.get('product__category', ''),
                category.get('total_revenue', 0),
                category.get('total_quantity', 0),
                category.get('transaction_count', 0)
            ])

    elif report_type == 'sales_rep_performance':
        # Write sales rep performance data
        writer.writerow(['Rank', 'Rep Name', 'Role', 'Total Revenue', 'Total Sales', 'Average Sale Value', 'Commission'])
        for rep in report_data.get('sales_rep_performance', []):
            writer.writerow([
                rep.get('rank', ''),
                rep.get('rep_name', ''),
                rep.get('role', ''),
                rep.get('total_revenue', 0),
                rep.get('total_sales', 0),
                rep.get('average_sale_value', 0),
                rep.get('commission', 0)
            ])

    elif report_type == 'financial':
        # Write financial data (profit margins)
        if 'product_margins' in report_data:
            writer.writerow(['Product Margins'])
            writer.writerow(['Product Name', 'Category', 'Total Revenue', 'Total Cost', 'Gross Profit', 'Gross Margin %'])
            for product in report_data.get('product_margins', []):
                writer.writerow([
                    product.get('product__name', ''),
                    product.get('product__category', ''),
                    product.get('total_revenue', 0),
                    product.get('total_cost', 0),
                    product.get('gross_profit', 0),
                    product.get('gross_margin_percent', 0)
                ])

    return response


def _export_json(report_data, report_type):
    """Export report data as JSON"""
    from django.http import HttpResponse
    import json

    response = HttpResponse(content_type='application/json')
    response['Content-Disposition'] = f'attachment; filename="{report_type}_report.json"'

    # Convert any datetime objects to strings for JSON serialization
    def json_serial(obj):
        if hasattr(obj, 'isoformat'):
            return obj.isoformat()
        raise TypeError(f"Type {type(obj)} not serializable")

    json.dump(report_data, response, indent=2, default=json_serial)
    return response


@api_view(['POST'])
@permission_classes([IsManagerRole])
def export_financial_report(request):
    """Export financial reports with Excel support (managers only, no admins)"""

    # Get user role
    user_role = 'manager'
    try:
        profile = request.user.profile
        if profile.role:
            user_role = profile.role.name
    except:
        pass

    # Get request parameters
    report_type = request.data.get('report_type', 'profit_loss')
    export_format = request.data.get('format', 'excel')
    period = request.data.get('period', 'monthly')
    start_date = request.data.get('start_date')
    end_date = request.data.get('end_date')

    # Parse dates if provided
    if start_date:
        try:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        except ValueError:
            return Response({
                'error': 'Invalid start_date format. Use YYYY-MM-DD'
            }, status=status.HTTP_400_BAD_REQUEST)

    if end_date:
        try:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        except ValueError:
            return Response({
                'error': 'Invalid end_date format. Use YYYY-MM-DD'
            }, status=status.HTTP_400_BAD_REQUEST)

    try:
        # Get report data
        if report_type == 'profit_loss':
            report_data = ReportService.get_profit_loss_report(
                period=period,
                start_date=start_date,
                end_date=end_date,
                user_role=user_role
            )
        elif report_type == 'cash_flow_comprehensive':
            report_data = ReportService.get_cash_flow_comprehensive_report(
                period=period,
                start_date=start_date,
                end_date=end_date,
                user_role=user_role
            )
        else:
            return Response({
                'error': 'Invalid report_type. Choose from: profit_loss, cash_flow_comprehensive'
            }, status=status.HTTP_400_BAD_REQUEST)

        if 'error' in report_data:
            return Response(report_data, status=status.HTTP_403_FORBIDDEN)

        # Generate export based on format
        if export_format == 'excel':
            # Check for openpyxl only when Excel export is requested
            try:
                import openpyxl
            except ImportError:
                return Response({
                    'error': 'Excel export requires openpyxl. Please install it: pip install openpyxl'
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            return _export_financial_excel(report_data, report_type, period)
        elif export_format == 'csv':
            return _export_financial_csv(report_data, report_type)
        else:
            return Response({
                'error': 'Invalid export format. Choose from: excel, csv'
            }, status=status.HTTP_400_BAD_REQUEST)

    except Exception as e:
        return Response({
            'error': 'Failed to export financial report',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


def _export_financial_excel(report_data, report_type, period):
    """Export financial report data as Excel with formatting and formulas"""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.chart import LineChart, BarChart, PieChart, Reference
        from django.http import HttpResponse
        import io
    except ImportError:
        return HttpResponse("Excel export requires openpyxl", status=500)

    # Create workbook
    wb = openpyxl.Workbook()

    # Define styles
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    currency_format = '"$"#,##0.00'
    percentage_format = '0.00%'

    if report_type == 'profit_loss':
        # Create P&L Summary sheet
        ws_summary = wb.active
        ws_summary.title = "P&L Summary"

        # Header
        ws_summary['A1'] = "Profit & Loss Statement"
        ws_summary['A1'].font = Font(bold=True, size=16)
        ws_summary['A2'] = f"Period: {report_data['date_range']['start_date']} to {report_data['date_range']['end_date']}"

        # Current period data
        current = report_data['current_period']
        row = 4

        # Revenue section
        ws_summary[f'A{row}'] = "REVENUE"
        ws_summary[f'A{row}'].font = header_font
        ws_summary[f'A{row}'].fill = header_fill
        row += 1

        ws_summary[f'A{row}'] = "Total Revenue"
        ws_summary[f'B{row}'] = current['total_revenue']
        ws_summary[f'B{row}'].number_format = currency_format
        row += 2

        # COGS section
        ws_summary[f'A{row}'] = "COST OF GOODS SOLD"
        ws_summary[f'A{row}'].font = header_font
        ws_summary[f'A{row}'].fill = header_fill
        row += 1

        ws_summary[f'A{row}'] = "Total COGS"
        ws_summary[f'B{row}'] = current['total_cogs']
        ws_summary[f'B{row}'].number_format = currency_format
        row += 1

        ws_summary[f'A{row}'] = "Gross Profit"
        ws_summary[f'B{row}'] = f"=B{row-3}-B{row-1}"  # Revenue - COGS
        ws_summary[f'B{row}'].number_format = currency_format
        ws_summary[f'A{row}'].font = Font(bold=True)
        row += 1

        ws_summary[f'A{row}'] = "Gross Margin %"
        ws_summary[f'B{row}'] = f"=B{row-1}/B{row-3}"  # Gross Profit / Revenue
        ws_summary[f'B{row}'].number_format = percentage_format
        row += 2

        # Expenses section (Product Costs)
        ws_summary[f'A{row}'] = "PRODUCT COSTS BY CATEGORY"
        ws_summary[f'A{row}'].font = header_font
        ws_summary[f'A{row}'].fill = header_fill
        row += 1

        expense_start_row = row
        for cost_item in report_data.get('product_cost_breakdown', []):
            ws_summary[f'A{row}'] = cost_item['category_display']
            ws_summary[f'B{row}'] = cost_item['total_cost']
            ws_summary[f'B{row}'].number_format = currency_format
            row += 1

        ws_summary[f'A{row}'] = "Total Expenses"
        ws_summary[f'B{row}'] = current['total_expenses']
        ws_summary[f'B{row}'].number_format = currency_format
        ws_summary[f'A{row}'].font = Font(bold=True)
        row += 2

        # Net profit
        ws_summary[f'A{row}'] = "NET PROFIT"
        ws_summary[f'B{row}'] = current['net_profit']  # Use direct value instead of formula
        ws_summary[f'B{row}'].number_format = currency_format
        ws_summary[f'A{row}'].font = Font(bold=True, size=14)
        ws_summary[f'B{row}'].font = Font(bold=True, size=14)
        row += 1

        ws_summary[f'A{row}'] = "Net Margin %"
        ws_summary[f'B{row}'] = current['net_margin_percent'] / 100  # Convert to decimal for percentage format
        ws_summary[f'B{row}'].number_format = percentage_format

        # Create Product Cost Breakdown sheet
        ws_products = wb.create_sheet("Product Cost Breakdown")
        ws_products['A1'] = "Product Cost by Category Breakdown"
        ws_products['A1'].font = Font(bold=True, size=14)

        # Headers
        headers = ['Product Category', 'Total Cost', 'Products', 'Quantity Sold', '% of Revenue']
        for col, header in enumerate(headers, 1):
            cell = ws_products.cell(row=3, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill

        # Data
        for row_idx, product in enumerate(report_data['product_cost_breakdown'], 4):
            ws_products.cell(row=row_idx, column=1, value=product['category_display'])
            ws_products.cell(row=row_idx, column=2, value=product['total_cost']).number_format = currency_format
            ws_products.cell(row=row_idx, column=3, value=product['product_count'])
            ws_products.cell(row=row_idx, column=4, value=product['total_quantity'])
            ws_products.cell(row=row_idx, column=5, value=product['percentage_of_revenue']/100).number_format = percentage_format

    elif report_type == 'cash_flow_comprehensive':
        # Create Cash Flow Summary sheet
        ws_summary = wb.active
        ws_summary.title = "Cash Flow Summary"

        # Header
        ws_summary['A1'] = "Cash Flow Statement"
        ws_summary['A1'].font = Font(bold=True, size=16)
        ws_summary['A2'] = f"Period: {report_data['date_range']['start_date']} to {report_data['date_range']['end_date']}"

        # Summary metrics
        summary = report_data['summary_metrics']
        row = 4

        ws_summary[f'A{row}'] = "CASH FLOW SUMMARY"
        ws_summary[f'A{row}'].font = header_font
        ws_summary[f'A{row}'].fill = header_fill
        row += 1

        metrics = [
            ('Total Cash Inflows', summary['total_cash_inflows']),
            ('Total Cash Outflows', summary['total_cash_outflows']),
            ('Net Cash Flow', summary['net_cash_flow']),
            ('Operating Cash Flow Ratio', summary['operating_cash_flow_ratio']/100)
        ]

        for label, value in metrics:
            ws_summary[f'A{row}'] = label
            ws_summary[f'B{row}'] = value
            if 'Ratio' in label:
                ws_summary[f'B{row}'].number_format = percentage_format
            else:
                ws_summary[f'B{row}'].number_format = currency_format
            if 'Net Cash Flow' in label:
                ws_summary[f'A{row}'].font = Font(bold=True)
                ws_summary[f'B{row}'].font = Font(bold=True)
            row += 1

        # Create Cash Flow Timeline sheet
        ws_timeline = wb.create_sheet("Cash Flow Timeline")
        ws_timeline['A1'] = "Cash Flow Timeline"
        ws_timeline['A1'].font = Font(bold=True, size=14)

        # Headers
        headers = ['Period', 'Cash Inflow', 'Cash Outflow', 'Net Cash Flow']
        for col, header in enumerate(headers, 1):
            cell = ws_timeline.cell(row=3, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill

        # Data
        for row_idx, flow_data in enumerate(report_data['cash_flow_timeline'], 4):
            ws_timeline.cell(row=row_idx, column=1, value=flow_data['period'])
            ws_timeline.cell(row=row_idx, column=2, value=flow_data['cash_inflow']).number_format = currency_format
            ws_timeline.cell(row=row_idx, column=3, value=flow_data['cash_outflow']).number_format = currency_format
            ws_timeline.cell(row=row_idx, column=4, value=flow_data['net_cash_flow']).number_format = currency_format

    # Auto-adjust column widths
    for ws in wb.worksheets:
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width

    # Save to BytesIO
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    # Create response
    response = HttpResponse(
        output.getvalue(),
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{report_type}_report.xlsx"'

    return response


def _export_financial_csv(report_data, report_type):
    """Export financial report data as CSV"""
    from django.http import HttpResponse
    import csv

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{report_type}_report.csv"'

    writer = csv.writer(response)

    if report_type == 'profit_loss':
        # P&L CSV export
        writer.writerow(['Profit & Loss Statement'])
        writer.writerow([f"Period: {report_data['date_range']['start_date']} to {report_data['date_range']['end_date']}"])
        writer.writerow([])

        current = report_data['current_period']
        writer.writerow(['CURRENT PERIOD METRICS'])
        writer.writerow(['Total Revenue', current['total_revenue']])
        writer.writerow(['Total COGS', current['total_cogs']])
        writer.writerow(['Total Expenses', current['total_expenses']])
        writer.writerow(['Net Profit', current['net_profit']])
        writer.writerow(['Net Margin %', current['net_margin_percent']])
        writer.writerow([])

        writer.writerow(['PRODUCT COST BREAKDOWN'])
        writer.writerow(['Product Category', 'Total Cost', 'Products', 'Quantity Sold', '% of Revenue'])
        for product in report_data['product_cost_breakdown']:
            writer.writerow([
                product['category_display'],
                product['total_cost'],
                product['product_count'],
                product['total_quantity'],
                product['percentage_of_revenue']
            ])

    elif report_type == 'cash_flow_comprehensive':
        # Cash Flow CSV export
        writer.writerow(['Cash Flow Statement'])
        writer.writerow([f"Period: {report_data['date_range']['start_date']} to {report_data['date_range']['end_date']}"])
        writer.writerow([])

        summary = report_data['summary_metrics']
        writer.writerow(['SUMMARY METRICS'])
        writer.writerow(['Total Cash Inflows', summary['total_cash_inflows']])
        writer.writerow(['Total Cash Outflows', summary['total_cash_outflows']])
        writer.writerow(['Net Cash Flow', summary['net_cash_flow']])
        writer.writerow(['Operating Cash Flow Ratio', summary['operating_cash_flow_ratio']])
        writer.writerow([])

        writer.writerow(['CASH FLOW TIMELINE'])
        writer.writerow(['Period', 'Cash Inflow', 'Cash Outflow', 'Net Cash Flow'])
        for flow_data in report_data['cash_flow_timeline']:
            writer.writerow([
                flow_data['period'],
                flow_data['cash_inflow'],
                flow_data['cash_outflow'],
                flow_data['net_cash_flow']
            ])

    return response
