"""
Product Performance Analysis Service

This module analyzes product sales performance to identify top-selling, 
lowest-selling, and underperforming products for better inventory decisions.
"""

from datetime import datetime, timedelta
from django.db.models import Sum, Count, Avg, F, Q, Case, When, DecimalField
from django.utils import timezone
from ..models import Product, Sale, SaleItem, Inventory
import logging

logger = logging.getLogger(__name__)

class ProductAnalysisService:
    """
    Service class for analyzing product performance and providing inventory recommendations.
    """
    
    def __init__(self):
        self.default_thresholds = {
            'top_performers_percentile': 80,  # Top 20% of products
            'bottom_performers_percentile': 20,  # Bottom 20% of products
            'underperforming_decline_threshold': -15,  # 15% decline in sales
            'discontinuation_threshold': 5,  # Products in bottom 5%
            'min_sales_for_analysis': 3,  # Minimum sales to be considered
            'top_performers_min_units': 25,  # Minimum units sold to be considered top performer
            'bottom_performers_min_units': 5  # Minimum units sold to be considered bottom performer
        }
    
    def get_time_period_filter(self, period='last_30_days'):
        """
        Get date filter for different time periods.
        
        Args:
            period (str): 'last_30_days', 'last_60_days', 'last_90_days', 
                         'last_quarter', 'last_year'
        
        Returns:
            datetime: Start date for filtering
        """
        now = timezone.now()
        
        if period == 'last_30_days':
            return now - timedelta(days=30)
        elif period == 'last_60_days':
            return now - timedelta(days=60)
        elif period == 'last_90_days':
            return now - timedelta(days=90)
        elif period == 'last_quarter':
            return now - timedelta(days=90)  # Approximate quarter
        elif period == 'last_year':
            return now - timedelta(days=365)
        else:
            return now - timedelta(days=30)  # Default to 30 days
    
    def get_product_performance_metrics(self, period='last_30_days'):
        """
        Calculate performance metrics for all products.
        
        Args:
            period (str): Time period for analysis
            
        Returns:
            QuerySet: Products with performance metrics
        """
        start_date = self.get_time_period_filter(period)
        
        # Calculate metrics for each product
        products = Product.objects.annotate(
            total_quantity_sold=Sum(
                'saleitem__quantity',
                filter=Q(saleitem__sale__date__gte=start_date)
            ),
            total_revenue=Sum(
                F('saleitem__quantity') * F('saleitem__price'),
                filter=Q(saleitem__sale__date__gte=start_date),
                output_field=DecimalField(max_digits=12, decimal_places=2)
            ),
            total_sales_count=Count(
                'saleitem__sale',
                filter=Q(saleitem__sale__date__gte=start_date),
                distinct=True
            ),
            avg_quantity_per_sale=Avg(
                'saleitem__quantity',
                filter=Q(saleitem__sale__date__gte=start_date)
            ),
            profit_margin=Case(
                When(total_revenue__gt=0, then=(
                    F('total_revenue') - (F('total_quantity_sold') * F('cost'))
                ) / F('total_revenue') * 100),
                default=0,
                output_field=DecimalField(max_digits=5, decimal_places=2)
            )
        ).filter(
            total_quantity_sold__isnull=False,
            total_quantity_sold__gte=self.default_thresholds['min_sales_for_analysis']
        ).order_by('-total_revenue')
        
        return products
    
    def classify_products_by_performance(self, period='last_30_days', custom_thresholds=None):
        """
        Classify products into performance categories.
        
        Args:
            period (str): Time period for analysis
            custom_thresholds (dict): Custom threshold values
            
        Returns:
            dict: Categorized products with performance data
        """
        thresholds = {**self.default_thresholds, **(custom_thresholds or {})}
        
        # Get products with performance metrics
        products = self.get_product_performance_metrics(period)
        
        if not products.exists():
            return {
                'top_performers': [],
                'bottom_performers': [],
                'underperformers': [],
                'average_performers': [],
                'analysis_period': period,
                'total_products_analyzed': 0
            }
        
        total_products = products.count()
        
        # Calculate percentile cutoffs
        top_cutoff = int(total_products * (thresholds['top_performers_percentile'] / 100))
        bottom_cutoff = int(total_products * (thresholds['bottom_performers_percentile'] / 100))
        discontinuation_cutoff = int(total_products * (thresholds['discontinuation_threshold'] / 100))
        
        # Get product lists
        all_products = list(products)

        # Top performers (by revenue and minimum units threshold)
        top_performers = [
            p for p in all_products[:top_cutoff]
            if (getattr(p, 'total_quantity_sold', 0) or 0) >= thresholds['top_performers_min_units']
        ] if top_cutoff > 0 else []

        # Bottom performers (by revenue but above minimum units threshold)
        bottom_performers = [
            p for p in all_products[-bottom_cutoff:]
            if (getattr(p, 'total_quantity_sold', 0) or 0) >= thresholds['bottom_performers_min_units']
        ] if bottom_cutoff > 0 else []
        
        # Underperformers (products with declining trends)
        underperformers = self.identify_underperforming_products(
            period, thresholds['underperforming_decline_threshold']
        )
        
        # Average performers (everything else)
        top_ids = {p.id for p in top_performers}
        bottom_ids = {p.id for p in bottom_performers}
        underperformer_ids = {p.id for p in underperformers}
        
        average_performers = [
            p for p in all_products 
            if p.id not in top_ids and p.id not in bottom_ids and p.id not in underperformer_ids
        ]
        
        return {
            'top_performers': self._format_product_data(top_performers),
            'bottom_performers': self._format_product_data(bottom_performers),
            'underperformers': self._format_product_data(underperformers),
            'average_performers': self._format_product_data(average_performers),
            'discontinuation_candidates': self._format_product_data(
                all_products[-discontinuation_cutoff:] if discontinuation_cutoff > 0 else []
            ),
            'analysis_period': period,
            'total_products_analyzed': total_products,
            'thresholds_used': thresholds
        }
    
    def identify_underperforming_products(self, period='last_30_days', decline_threshold=-15):
        """
        Identify products with declining sales trends.
        
        Args:
            period (str): Time period for analysis
            decline_threshold (float): Percentage decline threshold
            
        Returns:
            list: Products with declining performance
        """
        # Compare current period with previous period
        current_start = self.get_time_period_filter(period)
        
        # Calculate previous period (same duration)
        period_duration = timezone.now() - current_start
        previous_start = current_start - period_duration
        previous_end = current_start
        
        # Get current period sales
        current_sales = Product.objects.annotate(
            current_revenue=Sum(
                F('saleitem__quantity') * F('saleitem__price'),
                filter=Q(saleitem__sale__date__gte=current_start),
                output_field=DecimalField(max_digits=12, decimal_places=2)
            )
        ).filter(current_revenue__isnull=False)
        
        # Get previous period sales
        previous_sales = Product.objects.annotate(
            previous_revenue=Sum(
                F('saleitem__quantity') * F('saleitem__price'),
                filter=Q(
                    saleitem__sale__date__gte=previous_start,
                    saleitem__sale__date__lt=previous_end
                ),
                output_field=DecimalField(max_digits=12, decimal_places=2)
            )
        ).filter(previous_revenue__isnull=False)
        
        # Create lookup for previous sales
        previous_lookup = {p.id: p.previous_revenue for p in previous_sales}
        
        underperformers = []
        for product in current_sales:
            if product.id in previous_lookup:
                previous_rev = float(previous_lookup[product.id])
                current_rev = float(product.current_revenue or 0)
                
                if previous_rev > 0:
                    decline_percentage = ((current_rev - previous_rev) / previous_rev) * 100
                    
                    if decline_percentage <= decline_threshold:
                        # Add decline info to product
                        product.decline_percentage = decline_percentage
                        product.previous_revenue = previous_rev
                        product.current_revenue = current_rev
                        underperformers.append(product)
        
        return underperformers
    
    def get_inventory_recommendations(self, period='last_30_days'):
        """
        Generate inventory recommendations based on product performance.
        
        Args:
            period (str): Time period for analysis
            
        Returns:
            dict: Inventory recommendations
        """
        classification = self.classify_products_by_performance(period)
        recommendations = []
        
        # Recommendations for top performers
        for product_data in classification['top_performers']:
            try:
                inventory = Inventory.objects.get(product_id=product_data['id'])
                current_stock = inventory.quantity_in_stock
                reorder_level = inventory.reorder_level
                
                # Suggest increasing stock for top performers
                suggested_stock = max(current_stock * 1.5, reorder_level * 2)
                
                recommendations.append({
                    'product_id': product_data['id'],
                    'product_name': product_data['name'],
                    'category': 'top_performer',
                    'action': 'increase_stock',
                    'current_stock': current_stock,
                    'suggested_stock': int(suggested_stock),
                    'reason': f"High performer with {product_data['total_revenue']} revenue",
                    'priority': 'high'
                })
            except Inventory.DoesNotExist:
                continue
        
        # Recommendations for underperformers
        for product_data in classification['underperformers']:
            try:
                inventory = Inventory.objects.get(product_id=product_data['id'])
                current_stock = inventory.quantity_in_stock
                
                # Suggest reducing stock for underperformers
                suggested_stock = max(current_stock * 0.5, 5)  # Don't go below 5 units
                
                recommendations.append({
                    'product_id': product_data['id'],
                    'product_name': product_data['name'],
                    'category': 'underperformer',
                    'action': 'reduce_stock',
                    'current_stock': current_stock,
                    'suggested_stock': int(suggested_stock),
                    'reason': f"Declining performance: {product_data.get('decline_percentage', 'N/A')}% decline",
                    'priority': 'medium'
                })
            except Inventory.DoesNotExist:
                continue
        
        # Recommendations for discontinuation candidates
        for product_data in classification['discontinuation_candidates']:
            try:
                inventory = Inventory.objects.get(product_id=product_data['id'])
                
                recommendations.append({
                    'product_id': product_data['id'],
                    'product_name': product_data['name'],
                    'category': 'discontinuation_candidate',
                    'action': 'consider_discontinuation',
                    'current_stock': inventory.quantity_in_stock,
                    'suggested_stock': 0,
                    'reason': f"Very low performance: {product_data['total_revenue']} revenue",
                    'priority': 'low'
                })
            except Inventory.DoesNotExist:
                continue
        
        return {
            'recommendations': recommendations,
            'analysis_period': period,
            'total_recommendations': len(recommendations),
            'summary': {
                'increase_stock': len([r for r in recommendations if r['action'] == 'increase_stock']),
                'reduce_stock': len([r for r in recommendations if r['action'] == 'reduce_stock']),
                'consider_discontinuation': len([r for r in recommendations if r['action'] == 'consider_discontinuation'])
            }
        }
    
    def _format_product_data(self, products):
        """
        Format product data for API response.
        
        Args:
            products (list): List of product objects with annotations
            
        Returns:
            list: Formatted product data
        """
        formatted_data = []
        
        for product in products:
            data = {
                'id': product.id,
                'name': product.name,
                'category': product.category.name if product.category else 'Unknown',
                'price': float(product.price),
                'cost': float(product.cost),
                'total_quantity_sold': getattr(product, 'total_quantity_sold', 0) or 0,
                'total_revenue': float(getattr(product, 'total_revenue', 0) or 0),
                'total_sales_count': getattr(product, 'total_sales_count', 0) or 0,
                'avg_quantity_per_sale': float(getattr(product, 'avg_quantity_per_sale', 0) or 0),
                'profit_margin': float(getattr(product, 'profit_margin', 0) or 0),
            }
            
            # Add decline information if available
            if hasattr(product, 'decline_percentage'):
                data['decline_percentage'] = product.decline_percentage
                data['previous_revenue'] = product.previous_revenue
                data['current_revenue'] = product.current_revenue
            
            formatted_data.append(data)
        
        return formatted_data
