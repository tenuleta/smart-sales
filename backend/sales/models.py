from django.db import models
from django.contrib.auth.models import User, Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta
import re

def validate_ethiopian_phone(phone):
    """
    Validate Ethiopian phone number format
    Expected format: +251XXXXXXXXX (where X is 9 digits)
    """
    if not phone:
        return  # Optional field

    # Remove all non-digit characters except +
    cleaned = re.sub(r'[^\d+]', '', phone)

    # Check if it starts with +251 and has exactly 13 characters total
    if not re.match(r'^\+251\d{9}$', cleaned):
        raise ValidationError(
            'Phone number must be in Ethiopian format: +251XXXXXXXXX (9 digits after country code)'
        )

    # Check if the mobile prefix is valid (91-99 or 70-79)
    mobile_prefix = cleaned[4:6]  # Extract the 2 digits after +251
    valid_prefixes = [str(i) for i in range(91, 100)] + [str(i) for i in range(70, 80)]

    if mobile_prefix not in valid_prefixes:
        raise ValidationError(
            'Invalid Ethiopian mobile number. Must start with 91-99 or 70-79 after +251'
        )

# ------------------------------
# 1. Customer Model
# ------------------------------
class Customer(models.Model):
    name = models.CharField(max_length=255)
    email = models.EmailField(unique=True)
    phone = models.CharField(max_length=20, blank=True, null=True, validators=[validate_ethiopian_phone])
    address = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()
        if self.phone:
            validate_ethiopian_phone(self.phone)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

# ------------------------------
# 2. Category Model
# ------------------------------
class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Categories'

# ------------------------------
# 3. Product Model
# ------------------------------
class Product(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    cost = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products')
    unit = models.CharField(max_length=50, default='pcs')  # e.g., kg, L
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                models.functions.Lower('name'),
                name='unique_product_name_case_insensitive',
                violation_error_message='Product with this name already exists.'
            )
        ]

    def clean(self):
        super().clean()
        if self.name:
            # Check for case-insensitive uniqueness
            existing_products = Product.objects.filter(name__iexact=self.name.strip())
            if self.pk:
                existing_products = existing_products.exclude(pk=self.pk)

            if existing_products.exists():
                raise ValidationError({
                    'name': ValidationError(
                        'Product already registered.',
                        code='unique_product_name'
                    )
                })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

# ------------------------------
# 4. Sale Model (i.e., Order)
# ------------------------------
class Sale(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name='sales')
    employee = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='sales')
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    vat_rate = models.DecimalField(max_digits=5, decimal_places=4, default=0.15)  # 15% VAT
    vat_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    total = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=50, default='Completed')
    payment_method = models.CharField(max_length=50, default='Cash')
    notes = models.TextField(blank=True, null=True)

    def calculate_vat_totals(self):
        """Calculate subtotal, VAT amount, and total from sale items"""
        from decimal import Decimal

        # Calculate subtotal from all sale items
        self.subtotal = sum(
            item.quantity * item.price
            for item in self.items.all()
        ) or Decimal('0.00')

        # Ensure vat_rate is a Decimal for proper calculation
        vat_rate_decimal = Decimal(str(self.vat_rate))

        # Calculate VAT amount
        self.vat_amount = self.subtotal * vat_rate_decimal

        # Calculate total
        self.total = self.subtotal + self.vat_amount

    def save(self, *args, **kwargs):
        # Ensure total is not null for new sales
        if not self.pk and self.total is None:
            # Set a temporary total of 0 for new sales
            self.total = 0

        # If this is an update and we have items, recalculate totals
        if self.pk:
            self.calculate_vat_totals()

        super().save(*args, **kwargs)

    def __str__(self):
        return f"Sale {self.id} - {self.customer.name}"

# ------------------------------
# 4. SaleItem Model (line items)
# ------------------------------
class SaleItem(models.Model):
    sale = models.ForeignKey(Sale, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"

    @property
    def subtotal(self):
        return self.quantity * self.price

# ------------------------------
# 5. Inventory Model
# ------------------------------
class Inventory(models.Model):
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name='inventory')
    quantity_in_stock = models.IntegerField(default=0)
    reorder_level = models.IntegerField(default=10)
    last_updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.product.name} - {self.quantity_in_stock} in stock"

# ------------------------------
# 6. Forecast Model
# ------------------------------
class Forecast(models.Model):
    PERIOD_CHOICES = [
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
    ]

    MODEL_CHOICES = [
        ('arima', 'ARIMA'),
        ('exponential_smoothing', 'Exponential Smoothing'),
        ('moving_average', 'Moving Average'),
        ('linear_trend', 'Linear Trend'),
    ]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='forecasts')
    forecast_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    period_type = models.CharField(max_length=20, choices=PERIOD_CHOICES, default='monthly')
    predicted_quantity = models.IntegerField()
    predicted_revenue = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    confidence_level = models.FloatField(default=0.95)  # 95% confidence interval
    confidence_lower = models.IntegerField(null=True, blank=True)
    confidence_upper = models.IntegerField(null=True, blank=True)
    model_used = models.CharField(max_length=50, choices=MODEL_CHOICES, default='arima')
    accuracy = models.FloatField(null=True, blank=True)  # MAPE (Mean Absolute Percentage Error)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='forecasts_created')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        unique_together = ['product', 'forecast_date', 'period_type', 'model_used']

    def __str__(self):
        return f"{self.product.name} {self.period_type} forecast for {self.forecast_date}"

    def save(self, *args, **kwargs):
        # Calculate predicted revenue if not provided
        if not self.predicted_revenue and self.predicted_quantity:
            self.predicted_revenue = self.predicted_quantity * self.product.price
        super().save(*args, **kwargs)

# ------------------------------
# 7. Role Model
# ------------------------------
class Role(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('manager', 'Manager'),
        ('salesperson', 'Salesperson'),
    ]

    name = models.CharField(max_length=50, choices=ROLE_CHOICES, unique=True)
    display_name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    permissions = models.ManyToManyField(Permission, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.display_name

    class Meta:
        ordering = ['name']

# ------------------------------
# 8. UserProfile Model
# ------------------------------
class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.ForeignKey(Role, on_delete=models.SET_NULL, null=True, blank=True)
    phone = models.CharField(max_length=20, blank=True, null=True, validators=[validate_ethiopian_phone])
    department = models.CharField(max_length=100, blank=True, null=True)
    hire_date = models.DateField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        super().clean()
        if self.phone:
            validate_ethiopian_phone(self.phone)

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username} - {self.role.display_name if self.role else 'No Role'}"

    @property
    def role_name(self):
        return self.role.name if self.role else None

    @property
    def role_display_name(self):
        return self.role.display_name if self.role else 'No Role'

    def has_permission(self, permission_codename):
        """Check if user has a specific permission through their role"""
        if not self.role:
            return False
        return self.role.permissions.filter(codename=permission_codename).exists()

    def get_permissions(self):
        """Get all permissions for this user's role"""
        if not self.role:
            return Permission.objects.none()
        return self.role.permissions.all()

# ------------------------------
# 9. Expense Model
# ------------------------------
class Expense(models.Model):
    EXPENSE_CATEGORIES = [
        ('rent', 'Rent & Utilities'),
        ('salaries', 'Salaries & Benefits'),
        ('marketing', 'Marketing & Advertising'),
        ('supplies', 'Office Supplies'),
        ('equipment', 'Equipment & Maintenance'),
        ('travel', 'Travel & Transportation'),
        ('professional', 'Professional Services'),
        ('insurance', 'Insurance'),
        ('taxes', 'Taxes & Fees'),
        ('other', 'Other Expenses'),
    ]

    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.CharField(max_length=50, choices=EXPENSE_CATEGORIES)
    date = models.DateField()
    receipt_number = models.CharField(max_length=100, blank=True, null=True)
    vendor = models.CharField(max_length=255, blank=True, null=True)
    notes = models.TextField(blank=True, null=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='expenses_created')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.description} - {self.amount} ({self.get_category_display()})"

    class Meta:
        ordering = ['-date', '-created_at']

# ------------------------------
# 10. Notification Model
# ------------------------------
class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('sale_created', 'Sale Created'),
        ('low_stock', 'Low Stock Alert'),
        ('user_registered', 'User Registered'),
        ('role_changed', 'Role Changed'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    notification_type = models.CharField(max_length=50, choices=NOTIFICATION_TYPES)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    related_object_id = models.PositiveIntegerField(null=True, blank=True)
    related_object_type = models.CharField(max_length=50, null=True, blank=True)

    def __str__(self):
        return f"{self.title} - {self.user.username}"

    class Meta:
        ordering = ['-created_at']

# ------------------------------
# 10. Password Reset Token Model
# ------------------------------
class PasswordResetToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='password_reset_tokens')
    token = models.CharField(max_length=255, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used = models.BooleanField(default=False)
    used_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.expires_at:
            # Set expiration to 24 hours from creation
            self.expires_at = timezone.now() + timedelta(hours=24)
        super().save(*args, **kwargs)

    def is_expired(self):
        return timezone.now() > self.expires_at

    def is_valid(self):
        return not self.used and not self.is_expired()

    def mark_as_used(self):
        self.used = True
        self.used_at = timezone.now()
        self.save()

    def __str__(self):
        return f"Password reset token for {self.user.username} - {'Used' if self.used else 'Active'}"

    class Meta:
        ordering = ['-created_at']

# ------------------------------
# 11. (Built-in) User model from django.contrib.auth.models.User
# ------------------------------
# No need to redefine unless you're customizing it.
