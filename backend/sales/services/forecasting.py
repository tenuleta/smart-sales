"""
Sales Forecasting Service

This module provides various forecasting algorithms for predicting future sales
based on historical data. It includes ARIMA, Exponential Smoothing, Moving Average,
and Linear Trend models.
"""

try:
    import pandas as pd
    import numpy as np
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False

from datetime import datetime, timedelta
from django.db.models import Sum, Q
from django.utils import timezone
from ..models import Sale, SaleItem, Product, Forecast
from .product_analysis import ProductAnalysisService
import logging

logger = logging.getLogger(__name__)

class ForecastingService:
    """
    Service class for generating sales forecasts using various statistical models.
    """
    
    def __init__(self):
        self.min_data_points = 2  # Minimum historical data points required
    
    def get_historical_sales_data(self, product_id, start_date=None, end_date=None):
        """
        Retrieve historical sales data for a specific product.

        Args:
            product_id (int): Product ID
            start_date (datetime): Start date for historical data
            end_date (datetime): End date for historical data

        Returns:
            pandas.DataFrame or list: Historical sales data with dates and quantities
        """
        try:
            # Default to last 2 years if no dates provided
            if not end_date:
                end_date = timezone.now().date()
            if not start_date:
                start_date = end_date - timedelta(days=730)  # 2 years

            # Query sales data
            sales_data = SaleItem.objects.filter(
                product_id=product_id,
                sale__date__date__gte=start_date,
                sale__date__date__lte=end_date
            ).values(
                'sale__date__date'
            ).annotate(
                total_quantity=Sum('quantity')
            ).order_by('sale__date__date')

            if not PANDAS_AVAILABLE:
                # Return raw data as list of dictionaries
                return list(sales_data)

            # Convert to DataFrame
            if not sales_data:
                return pd.DataFrame(columns=['date', 'quantity'])

            df = pd.DataFrame(list(sales_data))
            df.rename(columns={'sale__date__date': 'date', 'total_quantity': 'quantity'}, inplace=True)
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)

            return df

        except Exception as e:
            logger.error(f"Error retrieving historical sales data: {e}")
            if PANDAS_AVAILABLE:
                return pd.DataFrame(columns=['date', 'quantity'])
            else:
                return []
    
    def prepare_time_series_data(self, df, period_type='monthly'):
        """
        Prepare time series data by aggregating to the specified period.

        Args:
            df (pandas.DataFrame or list): Raw sales data
            period_type (str): 'weekly', 'monthly', or 'quarterly'

        Returns:
            pandas.Series or list: Aggregated time series data
        """
        if not PANDAS_AVAILABLE:
            # Simple aggregation without pandas
            if not df:
                return []

            # Group by date and sum quantities
            date_totals = {}
            for item in df:
                date = item['sale__date__date']
                quantity = item['total_quantity']
                if date in date_totals:
                    date_totals[date] += quantity
                else:
                    date_totals[date] = quantity

            # Convert to list of values sorted by date
            sorted_dates = sorted(date_totals.keys())
            return [date_totals[date] for date in sorted_dates]

        # Pandas version
        if df.empty:
            return pd.Series(dtype=float)

        # Resample based on period type
        if period_type == 'weekly':
            resampled = df.resample('W').sum()
        elif period_type == 'monthly':
            resampled = df.resample('M').sum()
        elif period_type == 'quarterly':
            resampled = df.resample('Q').sum()
        else:
            raise ValueError(f"Invalid period_type: {period_type}")

        # Fill missing periods with 0
        resampled = resampled.fillna(0)

        return resampled['quantity']
    
    def moving_average_forecast(self, data, periods=1, window=3):
        """
        Generate forecast using Moving Average method.
        
        Args:
            data (pandas.Series): Historical time series data
            periods (int): Number of periods to forecast
            window (int): Moving average window size
            
        Returns:
            dict: Forecast results with predictions and confidence intervals
        """
        if len(data) < window:
            raise ValueError(f"Insufficient data. Need at least {window} data points.")
        
        # Calculate moving average
        ma = data.rolling(window=window).mean()
        last_ma = ma.iloc[-1]
        
        # Simple forecast: repeat last moving average
        forecasts = [last_ma] * periods
        
        # Calculate confidence intervals (simple approach using standard deviation)
        std_dev = data.rolling(window=window).std().iloc[-1]
        confidence_interval = 1.96 * std_dev  # 95% confidence
        
        lower_bounds = [max(0, f - confidence_interval) for f in forecasts]
        upper_bounds = [f + confidence_interval for f in forecasts]
        
        return {
            'forecasts': forecasts,
            'lower_bounds': lower_bounds,
            'upper_bounds': upper_bounds,
            'model': 'moving_average'
        }
    
    def exponential_smoothing_forecast(self, data, periods=1, alpha=0.3):
        """
        Generate forecast using Exponential Smoothing method.
        
        Args:
            data (pandas.Series): Historical time series data
            periods (int): Number of periods to forecast
            alpha (float): Smoothing parameter (0 < alpha < 1)
            
        Returns:
            dict: Forecast results with predictions and confidence intervals
        """
        if len(data) < 2:
            raise ValueError("Insufficient data. Need at least 2 data points.")
        
        # Simple exponential smoothing
        smoothed = [data.iloc[0]]
        for i in range(1, len(data)):
            smoothed.append(alpha * data.iloc[i] + (1 - alpha) * smoothed[-1])
        
        # Forecast
        last_smoothed = smoothed[-1]
        forecasts = [last_smoothed] * periods
        
        # Calculate confidence intervals
        residuals = data - pd.Series(smoothed, index=data.index)
        std_dev = residuals.std()
        confidence_interval = 1.96 * std_dev
        
        lower_bounds = [max(0, f - confidence_interval) for f in forecasts]
        upper_bounds = [f + confidence_interval for f in forecasts]
        
        return {
            'forecasts': forecasts,
            'lower_bounds': lower_bounds,
            'upper_bounds': upper_bounds,
            'model': 'exponential_smoothing'
        }
    
    def linear_trend_forecast(self, data, periods=1):
        """
        Generate forecast using Linear Trend method.
        
        Args:
            data (pandas.Series): Historical time series data
            periods (int): Number of periods to forecast
            
        Returns:
            dict: Forecast results with predictions and confidence intervals
        """
        if len(data) < 2:
            raise ValueError("Insufficient data. Need at least 2 data points.")
        
        # Prepare data for linear regression
        x = np.arange(len(data))
        y = data.values
        
        # Calculate linear trend
        slope, intercept = np.polyfit(x, y, 1)
        
        # Generate forecasts
        forecasts = []
        for i in range(periods):
            forecast_x = len(data) + i
            forecast_y = slope * forecast_x + intercept
            forecasts.append(max(0, forecast_y))  # Ensure non-negative
        
        # Calculate confidence intervals
        residuals = y - (slope * x + intercept)
        std_dev = np.std(residuals)
        confidence_interval = 1.96 * std_dev
        
        lower_bounds = [max(0, f - confidence_interval) for f in forecasts]
        upper_bounds = [f + confidence_interval for f in forecasts]
        
        return {
            'forecasts': forecasts,
            'lower_bounds': lower_bounds,
            'upper_bounds': upper_bounds,
            'model': 'linear_trend'
        }
    
    def simple_forecast(self, data, periods=1):
        """
        Generate forecast using simple methods when advanced libraries are not available.

        Args:
            data (list): Historical sales data
            periods (int): Number of periods to forecast

        Returns:
            dict: Forecast results with predictions and confidence intervals
        """
        if not data:
            # No historical data, return zero forecasts
            return {
                'forecasts': [0] * periods,
                'lower_bounds': [0] * periods,
                'upper_bounds': [0] * periods,
                'model': 'simple_average'
            }

        # Extract quantities from data
        quantities = [item['total_quantity'] for item in data]

        if len(quantities) < 2:
            # Very limited data, use the single value
            avg_quantity = quantities[0] if quantities else 0
            forecasts = [avg_quantity] * periods
            return {
                'forecasts': forecasts,
                'lower_bounds': [max(0, avg_quantity * 0.8)] * periods,
                'upper_bounds': [avg_quantity * 1.2] * periods,
                'model': 'simple_average'
            }

        # Calculate simple moving average of last 3 periods (or all if less than 3)
        window = min(3, len(quantities))
        recent_quantities = quantities[-window:]
        avg_quantity = sum(recent_quantities) / len(recent_quantities)

        # Calculate simple trend
        if len(quantities) >= 2:
            trend = (quantities[-1] - quantities[0]) / (len(quantities) - 1)
        else:
            trend = 0

        # Generate forecasts with trend
        forecasts = []
        for i in range(periods):
            forecast = avg_quantity + (trend * (i + 1))
            forecasts.append(max(0, forecast))  # Ensure non-negative

        # Simple confidence intervals (±20%)
        lower_bounds = [max(0, f * 0.8) for f in forecasts]
        upper_bounds = [f * 1.2 for f in forecasts]

        return {
            'forecasts': forecasts,
            'lower_bounds': lower_bounds,
            'upper_bounds': upper_bounds,
            'model': 'simple_trend'
        }

    def arima_forecast(self, data, periods=1):
        """
        Generate forecast using ARIMA method (simplified version).

        Args:
            data (pandas.Series or list): Historical time series data
            periods (int): Number of periods to forecast

        Returns:
            dict: Forecast results with predictions and confidence intervals
        """
        if not PANDAS_AVAILABLE:
            return self.simple_forecast(data, periods)

        try:
            from statsmodels.tsa.arima.model import ARIMA
            from statsmodels.stats.diagnostic import acorr_ljungbox

            if len(data) < 10:
                # Fall back to exponential smoothing for small datasets
                return self.exponential_smoothing_forecast(data, periods)

            # Auto ARIMA (simplified - using (1,1,1) as default)
            model = ARIMA(data, order=(1, 1, 1))
            fitted_model = model.fit()

            # Generate forecast
            forecast_result = fitted_model.forecast(steps=periods)
            conf_int = fitted_model.get_forecast(steps=periods).conf_int()

            forecasts = [max(0, f) for f in forecast_result]
            lower_bounds = [max(0, conf_int.iloc[i, 0]) for i in range(periods)]
            upper_bounds = [conf_int.iloc[i, 1] for i in range(periods)]

            return {
                'forecasts': forecasts,
                'lower_bounds': lower_bounds,
                'upper_bounds': upper_bounds,
                'model': 'arima'
            }

        except Exception as e:
            logger.warning(f"ARIMA forecast failed: {e}. Falling back to simple forecast.")
            return self.simple_forecast(data, periods)
    
    def generate_forecast(self, product_id, periods=6, period_type='monthly', model_type='arima', user=None):
        """
        Generate forecast for a specific product using the specified model.
        
        Args:
            product_id (int): Product ID
            periods (int): Number of periods to forecast
            period_type (str): 'weekly', 'monthly', or 'quarterly'
            model_type (str): 'arima', 'exponential_smoothing', 'moving_average', 'linear_trend'
            user (User): User generating the forecast
            
        Returns:
            list: List of Forecast objects created
        """
        try:
            product = Product.objects.get(id=product_id)
            
            # Get historical data
            historical_data = self.get_historical_sales_data(product_id)

            if not PANDAS_AVAILABLE:
                # Handle simple case without pandas
                if not historical_data:
                    raise ValueError("No historical sales data available for this product.")

                if len(historical_data) < self.min_data_points:
                    raise ValueError(f"Insufficient data. Need at least {self.min_data_points} data points.")

                time_series = historical_data
            else:
                # Handle pandas case
                if historical_data.empty:
                    raise ValueError("No historical sales data available for this product.")

                # Prepare time series data
                time_series = self.prepare_time_series_data(historical_data, period_type)
                if len(time_series) < self.min_data_points:
                    raise ValueError(f"Insufficient data. Need at least {self.min_data_points} data points.")
            
            # Generate forecast based on model type
            if not PANDAS_AVAILABLE:
                # Use simple forecasting for all models when pandas is not available
                forecast_result = self.simple_forecast(time_series, periods)
            else:
                if model_type == 'arima':
                    forecast_result = self.arima_forecast(time_series, periods)
                elif model_type == 'exponential_smoothing':
                    forecast_result = self.exponential_smoothing_forecast(time_series, periods)
                elif model_type == 'moving_average':
                    forecast_result = self.moving_average_forecast(time_series, periods)
                elif model_type == 'linear_trend':
                    forecast_result = self.linear_trend_forecast(time_series, periods)
                else:
                    raise ValueError(f"Invalid model_type: {model_type}")
            
            # Create forecast objects
            forecasts = []
            start_date = timezone.now().date()
            
            for i in range(periods):
                # Calculate forecast date based on period type
                if period_type == 'weekly':
                    forecast_date = start_date + timedelta(weeks=i+1)
                    end_date = forecast_date + timedelta(days=6)
                elif period_type == 'monthly':
                    # Approximate monthly calculation
                    forecast_date = start_date + timedelta(days=30*(i+1))
                    end_date = forecast_date + timedelta(days=29)
                elif period_type == 'quarterly':
                    forecast_date = start_date + timedelta(days=90*(i+1))
                    end_date = forecast_date + timedelta(days=89)
                
                predicted_quantity = int(round(forecast_result['forecasts'][i]))
                confidence_lower = int(round(forecast_result['lower_bounds'][i]))
                confidence_upper = int(round(forecast_result['upper_bounds'][i]))
                
                forecast = Forecast.objects.create(
                    product=product,
                    forecast_date=forecast_date,
                    end_date=end_date,
                    period_type=period_type,
                    predicted_quantity=predicted_quantity,
                    predicted_revenue=predicted_quantity * product.price,
                    confidence_level=0.95,
                    confidence_lower=confidence_lower,
                    confidence_upper=confidence_upper,
                    model_used=model_type,
                    created_by=user
                )
                forecasts.append(forecast)
            
            return forecasts
            
        except Exception as e:
            logger.error(f"Error generating forecast: {e}")
            raise
    
    def calculate_forecast_accuracy(self, forecast_id):
        """
        Calculate forecast accuracy by comparing with actual sales data.
        
        Args:
            forecast_id (int): Forecast ID
            
        Returns:
            float: MAPE (Mean Absolute Percentage Error)
        """
        try:
            forecast = Forecast.objects.get(id=forecast_id)
            
            # Get actual sales data for the forecast period
            actual_data = self.get_historical_sales_data(
                forecast.product.id,
                forecast.forecast_date,
                forecast.end_date
            )
            
            if actual_data.empty:
                return None  # No actual data available yet
            
            # Aggregate actual data based on period type
            actual_series = self.prepare_time_series_data(actual_data, forecast.period_type)
            
            if len(actual_series) == 0:
                return None
            
            actual_quantity = actual_series.sum()
            predicted_quantity = forecast.predicted_quantity
            
            # Calculate MAPE
            if actual_quantity == 0:
                return 0.0 if predicted_quantity == 0 else 100.0
            
            mape = abs(actual_quantity - predicted_quantity) / actual_quantity * 100
            
            # Update forecast accuracy
            forecast.accuracy = mape
            forecast.save()
            
            return mape

        except Exception as e:
            logger.error(f"Error calculating forecast accuracy: {e}")
            return None

    def auto_generate_forecasts_by_performance(self, period='last_30_days', user=None):
        """
        Automatically generate forecasts for products based on their performance category.

        Args:
            period (str): Time period for performance analysis
            user (User): User generating the forecasts

        Returns:
            dict: Results of forecast generation by category
        """
        try:
            analysis_service = ProductAnalysisService()
            classification = analysis_service.classify_products_by_performance(period)

            results = {
                'top_performers': [],
                'bottom_performers': [],
                'underperformers': [],
                'average_performers': [],
                'total_forecasts_generated': 0,
                'errors': []
            }

            # Generate forecasts for top performers (more aggressive forecasting)
            for product_data in classification['top_performers'][:10]:  # Limit to top 10
                try:
                    forecasts = self.generate_forecast(
                        product_id=product_data['id'],
                        periods=6,  # 6 months ahead
                        period_type='monthly',
                        model_type='arima',  # Use best model for top performers
                        user=user
                    )
                    results['top_performers'].extend([f.id for f in forecasts])
                    results['total_forecasts_generated'] += len(forecasts)
                except Exception as e:
                    results['errors'].append(f"Top performer {product_data['name']}: {str(e)}")

            # Generate forecasts for underperformers (conservative forecasting)
            for product_data in classification['underperformers'][:5]:  # Limit to 5
                try:
                    forecasts = self.generate_forecast_with_discontinuation_analysis(
                        product_id=product_data['id'],
                        periods=3,  # Shorter forecast period
                        period_type='monthly',
                        model_type='moving_average',  # Conservative model
                        user=user
                    )
                    results['underperformers'].extend([f.id for f in forecasts])
                    results['total_forecasts_generated'] += len(forecasts)
                except Exception as e:
                    results['errors'].append(f"Underperformer {product_data['name']}: {str(e)}")

            # Generate forecasts for average performers (standard forecasting)
            for product_data in classification['average_performers'][:8]:  # Limit to 8
                try:
                    forecasts = self.generate_forecast(
                        product_id=product_data['id'],
                        periods=4,  # 4 months ahead
                        period_type='monthly',
                        model_type='exponential_smoothing',
                        user=user
                    )
                    results['average_performers'].extend([f.id for f in forecasts])
                    results['total_forecasts_generated'] += len(forecasts)
                except Exception as e:
                    results['errors'].append(f"Average performer {product_data['name']}: {str(e)}")

            # Generate forecasts for bottom performers (minimal forecasting)
            for product_data in classification['bottom_performers'][:3]:  # Limit to 3
                try:
                    forecasts = self.generate_forecast(
                        product_id=product_data['id'],
                        periods=2,  # Short forecast period
                        period_type='monthly',
                        model_type='linear_trend',
                        user=user
                    )
                    results['bottom_performers'].extend([f.id for f in forecasts])
                    results['total_forecasts_generated'] += len(forecasts)
                except Exception as e:
                    results['errors'].append(f"Bottom performer {product_data['name']}: {str(e)}")

            return results

        except Exception as e:
            logger.error(f"Error in auto-generating forecasts: {e}")
            raise

    def generate_forecast_with_discontinuation_analysis(self, product_id, periods=3, period_type='monthly', model_type='moving_average', user=None):
        """
        Generate forecast with discontinuation recommendation for underperforming products.

        Args:
            product_id (int): Product ID
            periods (int): Number of periods to forecast
            period_type (str): 'weekly', 'monthly', or 'quarterly'
            model_type (str): Forecasting model to use
            user (User): User generating the forecast

        Returns:
            list: List of Forecast objects with discontinuation flags
        """
        try:
            # Generate regular forecasts
            forecasts = self.generate_forecast(product_id, periods, period_type, model_type, user)

            # Analyze if product should be discontinued
            analysis_service = ProductAnalysisService()
            product_metrics = analysis_service.get_product_performance_metrics('last_90_days')
            product = product_metrics.filter(id=product_id).first()

            if product:
                # Check discontinuation criteria
                total_revenue = float(getattr(product, 'total_revenue', 0) or 0)
                total_quantity = getattr(product, 'total_quantity_sold', 0) or 0

                # Flag for discontinuation if very low performance
                discontinuation_recommended = (
                    total_revenue < 1000 or  # Less than $1000 revenue in 90 days
                    total_quantity < 10 or   # Less than 10 units sold in 90 days
                    all(f.predicted_quantity < 5 for f in forecasts)  # All forecasts predict <5 units
                )

                # Add discontinuation flag to forecast notes (we'll need to add this field)
                for forecast in forecasts:
                    if discontinuation_recommended:
                        # For now, we'll store this in the model_used field with a prefix
                        forecast.model_used = f"discontinuation_candidate_{forecast.model_used}"
                        forecast.save()

            return forecasts

        except Exception as e:
            logger.error(f"Error generating forecast with discontinuation analysis: {e}")
            raise

    def calculate_inventory_cost_savings(self, recommendations):
        """
        Calculate potential cost savings from inventory recommendations.

        Args:
            recommendations (list): List of inventory recommendations

        Returns:
            dict: Cost savings analysis
        """
        try:
            total_savings = 0
            savings_breakdown = []

            for rec in recommendations:
                if rec['action'] == 'reduce_stock':
                    try:
                        product = Product.objects.get(id=rec['product_id'])
                        stock_reduction = rec['current_stock'] - rec['suggested_stock']
                        cost_per_unit = float(product.cost)
                        savings = stock_reduction * cost_per_unit

                        if savings > 0:
                            total_savings += savings
                            savings_breakdown.append({
                                'product_name': rec['product_name'],
                                'stock_reduction': stock_reduction,
                                'cost_per_unit': cost_per_unit,
                                'savings': savings
                            })
                    except Product.DoesNotExist:
                        continue

            return {
                'total_potential_savings': total_savings,
                'savings_breakdown': savings_breakdown,
                'products_with_savings': len(savings_breakdown)
            }

        except Exception as e:
            logger.error(f"Error calculating inventory cost savings: {e}")
            return {'total_potential_savings': 0, 'savings_breakdown': [], 'products_with_savings': 0}
