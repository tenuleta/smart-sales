"""
Reporting Service for Smart Sales Application
Provides comprehensive reporting functionality including sales performance,
financial analysis, and export capabilities.
"""

from django.db.models import Sum, Count, Avg, F, Q, Max, Min
from django.db.models.functions import TruncMonth, TruncQuarter, TruncYear, TruncDay
from django.utils import timezone
from datetime import datetime, timedelta
from decimal import Decimal
from collections import defaultdict
from ..models import Sale, SaleItem, Product, Customer, User, UserProfile, Expense


class ReportService:
    """Service class for generating various reports and analytics"""
    
    @staticmethod
    def get_sales_performance_report(period='monthly', start_date=None, end_date=None, user_role='salesperson'):
        """
        Generate comprehensive sales performance report
        
        Args:
            period: 'daily', 'monthly', 'quarterly', 'yearly'
            start_date: Start date for the report
            end_date: End date for the report
            user_role: User role for permission-based filtering
        """
        # Set default date range if not provided
        if not end_date:
            end_date = timezone.now().date()
        if not start_date:
            if period == 'daily':
                start_date = end_date - timedelta(days=30)
            elif period == 'monthly':
                start_date = end_date - timedelta(days=365)
            elif period == 'quarterly':
                start_date = end_date - timedelta(days=730)
            else:  # yearly
                start_date = end_date - timedelta(days=1095)
        
        # Base queryset
        sales_qs = Sale.objects.filter(
            date__date__gte=start_date,
            date__date__lte=end_date
        )
        
        # Aggregate by period
        if period == 'daily':
            trunc_func = TruncDay
        elif period == 'monthly':
            trunc_func = TruncMonth
        elif period == 'quarterly':
            trunc_func = TruncQuarter
        else:  # yearly
            trunc_func = TruncYear
        
        # Sales trends
        sales_trends = sales_qs.annotate(
            period=trunc_func('date')
        ).values('period').annotate(
            total_revenue=Sum('total'),
            transaction_count=Count('id'),
            average_order_value=Avg('total')
        ).order_by('period')
        
        # Category breakdown
        category_breakdown = SaleItem.objects.filter(
            sale__date__date__gte=start_date,
            sale__date__date__lte=end_date
        ).values('product__category').annotate(
            total_revenue=Sum(F('quantity') * F('price')),
            total_quantity=Sum('quantity'),
            transaction_count=Count('sale', distinct=True)
        ).order_by('-total_revenue')
        
        # Payment method breakdown
        payment_breakdown = sales_qs.values('payment_method').annotate(
            total_revenue=Sum('total'),
            transaction_count=Count('id')
        ).order_by('-total_revenue')
        
        # Calculate period comparisons
        previous_period_start = start_date - (end_date - start_date)
        previous_period_end = start_date
        
        current_metrics = sales_qs.aggregate(
            total_revenue=Sum('total') or 0,
            transaction_count=Count('id'),
            average_order_value=Avg('total') or 0
        )
        
        previous_metrics = Sale.objects.filter(
            date__date__gte=previous_period_start,
            date__date__lte=previous_period_end
        ).aggregate(
            total_revenue=Sum('total') or 0,
            transaction_count=Count('id'),
            average_order_value=Avg('total') or 0
        )
        
        # Calculate growth percentages
        def calculate_growth(current, previous):
            if previous == 0:
                return 100 if current > 0 else 0
            return ((current - previous) / previous) * 100
        
        growth_metrics = {
            'revenue_growth': calculate_growth(
                current_metrics['total_revenue'], 
                previous_metrics['total_revenue']
            ),
            'transaction_growth': calculate_growth(
                current_metrics['transaction_count'], 
                previous_metrics['transaction_count']
            ),
            'aov_growth': calculate_growth(
                current_metrics['average_order_value'], 
                previous_metrics['average_order_value']
            )
        }
        
        return {
            'period': period,
            'date_range': {
                'start_date': start_date,
                'end_date': end_date
            },
            'current_metrics': current_metrics,
            'growth_metrics': growth_metrics,
            'sales_trends': list(sales_trends),
            'category_breakdown': list(category_breakdown),
            'payment_breakdown': list(payment_breakdown),
            'top_products': ReportService._get_top_products(start_date, end_date)
        }
    
    @staticmethod
    def get_sales_rep_performance_report(start_date=None, end_date=None, user_role='manager'):
        """
        Generate sales representative performance report
        Only accessible to managers (admins are restricted)
        """
        if user_role not in ['manager']:
            return {'error': 'Insufficient permissions'}
        
        # Set default date range
        if not end_date:
            end_date = timezone.now().date()
        if not start_date:
            start_date = end_date - timedelta(days=90)  # Last 3 months
        
        try:
            # Get all sales reps (users with salesperson or manager roles)
            all_sales_reps = User.objects.filter(
                profile__role__name__in=['salesperson', 'manager']
            ).select_related('profile', 'profile__role').distinct()

            rep_performance = []

            for rep in all_sales_reps:
                # Get sales for this rep in the date range
                rep_sales = Sale.objects.filter(
                    employee=rep,
                    date__date__gte=start_date,
                    date__date__lte=end_date
                )

                # Calculate metrics
                metrics = rep_sales.aggregate(
                    total_revenue=Sum('total'),
                    total_sales=Count('id'),
                    average_sale_value=Avg('total')
                )

                # Handle None values from aggregation
                total_revenue = metrics['total_revenue'] or Decimal('0')
                total_sales = metrics['total_sales'] or 0
                average_sale_value = metrics['average_sale_value'] or Decimal('0')

                rep_performance.append({
                    'rep_id': rep.id,
                    'rep_name': f"{rep.first_name} {rep.last_name}".strip() or rep.username,
                    'role': rep.profile.role.display_name if rep.profile and rep.profile.role else 'No Role',
                    'total_revenue': float(total_revenue),
                    'total_sales': total_sales,
                    'average_sale_value': float(average_sale_value)
                })

        except Exception as e:
            # Log the error and return a meaningful error message
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Error generating sales rep performance report: {str(e)}")
            return {
                'error': 'Failed to generate sales rep performance report',
                'details': str(e)
            }
        
        # Sort by total revenue
        rep_performance.sort(key=lambda x: x['total_revenue'], reverse=True)
        
        # Add rankings
        for i, rep in enumerate(rep_performance):
            rep['rank'] = i + 1
        
        # Calculate summary metrics
        total_revenue = sum(rep['total_revenue'] for rep in rep_performance)
        total_sales = sum(rep['total_sales'] for rep in rep_performance)
        average_sale_value = total_revenue / total_sales if total_sales > 0 else 0

        return {
            'date_range': {
                'start_date': start_date,
                'end_date': end_date
            },
            'sales_rep_performance': rep_performance,
            'summary': {
                'total_reps': len(rep_performance),
                'total_revenue': total_revenue,
                'total_sales': total_sales,
                'average_sale_value': average_sale_value
            }
        }

    @staticmethod
    def get_cash_flow_comprehensive_report(period='monthly', start_date=None, end_date=None, user_role='manager'):
        """
        Generate comprehensive cash flow report
        Only accessible to managers (admins are restricted)
        """
        if user_role not in ['manager']:
            return {'error': 'Insufficient permissions'}

        # Set default date range
        if not end_date:
            end_date = timezone.now().date()
        if not start_date:
            if period == 'monthly':
                start_date = end_date - timedelta(days=30)
            elif period == 'quarterly':
                start_date = end_date - timedelta(days=90)
            elif period == 'yearly':
                start_date = end_date - timedelta(days=365)
            else:
                start_date = end_date - timedelta(days=30)

        return ReportService._get_cash_flow_report(start_date, end_date)

    @staticmethod
    def get_financial_report(report_type='profit_margin', start_date=None, end_date=None, user_role='manager', limit=10, search_query=None):
        """
        Generate financial reports including profit margins and cash flow
        Only accessible to managers (admins are restricted)
        """
        if user_role not in ['manager']:
            return {'error': 'Insufficient permissions'}

        # Set default date range
        if not end_date:
            end_date = timezone.now().date()
        if not start_date:
            start_date = end_date - timedelta(days=90)

        if report_type == 'profit_margin':
            return ReportService._get_profit_margin_analysis(start_date, end_date, limit, search_query)
        elif report_type == 'cash_flow':
            return ReportService._get_cash_flow_report(start_date, end_date)
        else:
            return {'error': 'Invalid report type'}
    
    @staticmethod
    def _get_profit_margin_analysis(start_date, end_date, limit=10, search_query=None):
        """Calculate profit margin analysis with optional search and limit"""
        # Product-level profit margins query
        product_margins_query = SaleItem.objects.filter(
            sale__date__date__gte=start_date,
            sale__date__date__lte=end_date
        )

        # Add search filter if provided
        if search_query:
            product_margins_query = product_margins_query.filter(
                product__name__icontains=search_query
            )

        # Get product margins with aggregation
        product_margins = product_margins_query.values(
            'product__name', 'product__category__name', 'product__cost', 'product__price'
        ).annotate(
            total_revenue=Sum(F('quantity') * F('price')),
            total_cost=Sum(F('quantity') * F('product__cost')),
            total_quantity=Sum('quantity')
        ).order_by('-total_revenue')

        # Apply limit only if no search query (show all search results)
        if not search_query and limit:
            product_margins = product_margins[:limit]
        
        # Calculate margins (net profit since we only track product costs)
        for item in product_margins:
            revenue = item['total_revenue'] or 0
            cost = item['total_cost'] or 0
            item['net_profit'] = revenue - cost
            item['net_margin_percent'] = ((revenue - cost) / revenue * 100) if revenue > 0 else 0
        
        # Category-level margins
        category_margins = {}
        for item in product_margins:
            category = item['product__category__name']
            if category not in category_margins:
                category_margins[category] = {
                    'total_revenue': 0,
                    'total_cost': 0,
                    'total_quantity': 0
                }
            category_margins[category]['total_revenue'] += item['total_revenue'] or 0
            category_margins[category]['total_cost'] += item['total_cost'] or 0
            category_margins[category]['total_quantity'] += item['total_quantity'] or 0
        
        # Calculate category margins (net profit since we only track product costs)
        for category, data in category_margins.items():
            revenue = data['total_revenue']
            cost = data['total_cost']
            data['net_profit'] = revenue - cost
            data['net_margin_percent'] = ((revenue - cost) / revenue * 100) if revenue > 0 else 0
        
        return {
            'date_range': {
                'start_date': start_date,
                'end_date': end_date
            },
            'product_margins': list(product_margins),
            'category_margins': [
                {'category': k, **v} for k, v in category_margins.items()
            ],
            'search_metadata': {
                'search_query': search_query,
                'limit_applied': limit if not search_query else None,
                'total_results': len(product_margins),
                'is_search_result': bool(search_query)
            }
        }
    
    @staticmethod
    def _get_cash_flow_report(start_date, end_date):
        """Generate cash flow report"""
        # Daily cash flow
        daily_sales = Sale.objects.filter(
            date__date__gte=start_date,
            date__date__lte=end_date
        ).annotate(
            day=TruncDay('date')
        ).values('day').annotate(
            daily_revenue=Sum('total')
        ).order_by('day')
        
        # Payment method analysis
        payment_analysis = Sale.objects.filter(
            date__date__gte=start_date,
            date__date__lte=end_date
        ).values('payment_method').annotate(
            total_amount=Sum('total'),
            transaction_count=Count('id')
        ).order_by('-total_amount')
        
        return {
            'date_range': {
                'start_date': start_date,
                'end_date': end_date
            },
            'daily_cash_flow': list(daily_sales),
            'payment_analysis': list(payment_analysis),
            'total_cash_flow': sum(item['daily_revenue'] for item in daily_sales)
        }
    
    @staticmethod
    def _get_top_products(start_date, end_date, limit=10):
        """Get top performing products by revenue"""
        return SaleItem.objects.filter(
            sale__date__date__gte=start_date,
            sale__date__date__lte=end_date
        ).values('product__name', 'product__category').annotate(
            total_revenue=Sum(F('quantity') * F('price')),
            total_quantity=Sum('quantity'),
            transaction_count=Count('sale', distinct=True)
        ).order_by('-total_revenue')[:limit]

    @staticmethod
    def get_detailed_report(start_date=None, end_date=None, user_role='manager'):
        """
        Generate detailed product-level sales report with comprehensive financial data
        Columns: Product Name, Units Sold, Selling Price (per unit), Cost (per unit),
                Revenue, Cost of Goods Sold, Profit, Profit Margin (%)
        """
        if user_role not in ['manager', 'admin']:
            return {'error': 'Insufficient permissions'}

        # Set default date range
        if not end_date:
            end_date = timezone.now().date()
        if not start_date:
            start_date = end_date - timedelta(days=90)

        # Get detailed product sales data
        detailed_data = SaleItem.objects.filter(
            sale__date__date__gte=start_date,
            sale__date__date__lte=end_date
        ).values(
            'product__name',
            'product__price',
            'product__cost'
        ).annotate(
            units_sold=Sum('quantity'),
            total_revenue=Sum(F('quantity') * F('price')),
            total_cost_of_goods_sold=Sum(F('quantity') * F('product__cost'))
        ).order_by('-total_revenue')

        # Calculate additional metrics for each product
        report_data = []
        for item in detailed_data:
            revenue = float(item['total_revenue'] or 0)
            cogs = float(item['total_cost_of_goods_sold'] or 0)
            profit = revenue - cogs
            profit_margin = (profit / revenue * 100) if revenue > 0 else 0

            report_data.append({
                'product_name': item['product__name'],
                'units_sold': int(item['units_sold'] or 0),
                'selling_price_per_unit': float(item['product__price'] or 0),
                'cost_per_unit': float(item['product__cost'] or 0),
                'revenue': revenue,
                'cost_of_goods_sold': cogs,
                'profit': profit,
                'profit_margin_percent': profit_margin
            })

        # Calculate summary metrics
        total_revenue = sum(item['revenue'] for item in report_data)
        total_cogs = sum(item['cost_of_goods_sold'] for item in report_data)
        total_profit = total_revenue - total_cogs
        overall_margin = (total_profit / total_revenue * 100) if total_revenue > 0 else 0

        return {
            'date_range': {
                'start_date': start_date.strftime('%Y-%m-%d'),
                'end_date': end_date.strftime('%Y-%m-%d')
            },
            'summary': {
                'total_products': len(report_data),
                'total_revenue': total_revenue,
                'total_cost_of_goods_sold': total_cogs,
                'total_profit': total_profit,
                'overall_profit_margin': overall_margin
            },
            'detailed_data': report_data
        }

    @staticmethod
    def get_profit_loss_report(period='monthly', start_date=None, end_date=None, user_role='manager'):
        """
        Generate comprehensive Profit & Loss report
        Only accessible to managers (admins are restricted)
        """
        if user_role not in ['manager']:
            return {'error': 'Insufficient permissions'}

        # Set default date range
        if not end_date:
            end_date = timezone.now().date()
        if not start_date:
            if period == 'monthly':
                start_date = end_date - timedelta(days=30)
            elif period == 'quarterly':
                start_date = end_date - timedelta(days=90)
            elif period == 'yearly':
                start_date = end_date - timedelta(days=365)
            else:
                start_date = end_date - timedelta(days=30)

        # Calculate total revenue from sales
        sales_qs = Sale.objects.filter(
            date__date__gte=start_date,
            date__date__lte=end_date
        )
        total_revenue = sales_qs.aggregate(Sum('total'))['total__sum'] or Decimal('0')

        # Calculate COGS (Cost of Goods Sold)
        cogs_data = SaleItem.objects.filter(
            sale__date__date__gte=start_date,
            sale__date__date__lte=end_date
        ).aggregate(
            total_cogs=Sum(F('quantity') * F('product__cost'))
        )
        total_cogs = cogs_data['total_cogs'] or Decimal('0')

        # Since we only track product costs (no other business expenses),
        # net profit = revenue - product costs (COGS)
        net_profit = total_revenue - total_cogs
        net_margin_percent = (net_profit / total_revenue * 100) if total_revenue > 0 else 0

        # Get product costs by category
        product_costs_breakdown = SaleItem.objects.filter(
            sale__date__date__gte=start_date,
            sale__date__date__lte=end_date
        ).values('product__category__name').annotate(
            total_cost=Sum(F('quantity') * F('product__cost')),
            product_count=Count('product', distinct=True),
            total_quantity=Sum('quantity')
        ).order_by('-total_cost')

        # Total product costs (this is our only tracked expense)
        total_expenses = total_cogs

        # Historical comparison (previous period)
        previous_start = start_date - (end_date - start_date)
        previous_end = start_date - timedelta(days=1)

        previous_revenue = Sale.objects.filter(
            date__date__gte=previous_start,
            date__date__lte=previous_end
        ).aggregate(Sum('total'))['total__sum'] or Decimal('0')

        previous_cogs = SaleItem.objects.filter(
            sale__date__date__gte=previous_start,
            sale__date__date__lte=previous_end
        ).aggregate(
            total_cogs=Sum(F('quantity') * F('product__cost'))
        )['total_cogs'] or Decimal('0')

        # Since we only track product costs, net profit = revenue - COGS
        previous_expenses = previous_cogs
        previous_net_profit = previous_revenue - previous_cogs

        # Calculate growth metrics
        def calculate_growth(current, previous):
            if previous == 0:
                return 100 if current > 0 else 0
            return ((current - previous) / previous * 100)

        return {
            'period': period,
            'date_range': {
                'start_date': start_date,
                'end_date': end_date
            },
            'current_period': {
                'total_revenue': float(total_revenue),
                'total_cogs': float(total_cogs),
                'total_expenses': float(total_expenses),
                'net_profit': float(net_profit),
                'net_margin_percent': float(net_margin_percent)
            },
            'previous_period': {
                'total_revenue': float(previous_revenue),
                'total_cogs': float(previous_cogs),
                'total_expenses': float(previous_expenses),
                'net_profit': float(previous_net_profit)
            },
            'growth_metrics': {
                'revenue_growth': float(calculate_growth(total_revenue, previous_revenue)),
                'net_profit_growth': float(calculate_growth(net_profit, previous_net_profit))
            },
            'product_cost_breakdown': [
                {
                    'category': item['product__category__name'],
                    'category_display': item['product__category__name'].title() if item['product__category__name'] else 'Unknown',
                    'total_cost': float(item['total_cost']),
                    'product_count': item['product_count'],
                    'total_quantity': item['total_quantity'],
                    'percentage_of_revenue': float((item['total_cost'] / total_revenue * 100) if total_revenue > 0 else 0)
                }
                for item in product_costs_breakdown
            ]
        }

    @staticmethod
    def get_cash_flow_report(period='monthly', start_date=None, end_date=None, user_role='manager'):
        """
        Generate comprehensive Cash Flow report
        Only accessible to managers (admins are restricted)
        """
        if user_role not in ['manager']:
            return {'error': 'Insufficient permissions'}

        try:
            # Set default date range
            if not end_date:
                end_date = timezone.now().date()
            if not start_date:
                if period == 'monthly':
                    start_date = end_date - timedelta(days=30)
                elif period == 'quarterly':
                    start_date = end_date - timedelta(days=90)
                elif period == 'yearly':
                    start_date = end_date - timedelta(days=365)
                else:
                    start_date = end_date - timedelta(days=30)

            # Get total sales revenue (cash inflows)
            total_sales = Sale.objects.filter(
                date__date__gte=start_date,
                date__date__lte=end_date
            ).aggregate(
                total_revenue=Sum('total'),
                transaction_count=Count('id')
            )

            # Get total expenses (cash outflows)
            total_expenses = Expense.objects.filter(
                date__gte=start_date,
                date__lte=end_date
            ).aggregate(
                total_expenses=Sum('amount'),
                expense_count=Count('id')
            )

            # Handle None values
            total_revenue = total_sales.get('total_revenue') or 0
            total_expense_amount = total_expenses.get('total_expenses') or 0
            transaction_count = total_sales.get('transaction_count') or 0
            expense_count = total_expenses.get('expense_count') or 0

            # Calculate net cash flow
            net_cash_flow = total_revenue - total_expense_amount

            # Get expense breakdown by category
            expense_breakdown = list(Expense.objects.filter(
                date__gte=start_date,
                date__lte=end_date
            ).values('category').annotate(
                total_amount=Sum('amount'),
                count=Count('id')
            ).order_by('-total_amount'))

            return {
                'cash_flow_data': [{
                    'period': f"{start_date} to {end_date}",
                    'total_inflow': float(total_revenue),
                    'total_outflow': float(total_expense_amount),
                    'net_cash_flow': float(net_cash_flow),
                    'transaction_count': transaction_count,
                    'expense_count': expense_count
                }],
                'expense_breakdown': expense_breakdown,
                'summary': {
                    'total_inflows': float(total_revenue),
                    'total_outflows': float(total_expense_amount),
                    'net_cash_flow': float(net_cash_flow),
                    'total_transactions': transaction_count,
                    'total_expenses': expense_count
                },
                'date_range': {
                    'start_date': start_date.strftime('%Y-%m-%d'),
                    'end_date': end_date.strftime('%Y-%m-%d'),
                    'period': period
                }
            }

        except Exception as e:
            return {
                'error': f'Error generating cash flow report: {str(e)}',
                'cash_flow_data': [],
                'expense_breakdown': [],
                'summary': {
                    'total_inflows': 0,
                    'total_outflows': 0,
                    'net_cash_flow': 0,
                    'total_transactions': 0,
                    'total_expenses': 0
                }
            }


