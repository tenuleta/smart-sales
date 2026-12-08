from rest_framework import serializers
from django.contrib.auth.models import User, Permission
from django.core.exceptions import ValidationError as DjangoValidationError
from .models import Customer, Product, Sale, SaleItem, Inventory, Forecast, Role, UserProfile, Expense, Category

class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ['id', 'name', 'email', 'phone', 'address', 'created_at']

class ProductSerializer(serializers.ModelSerializer):
    inventory_stock = serializers.SerializerMethodField()
    inventory_reorder_level = serializers.SerializerMethodField()
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Product
        fields = ['id', 'name', 'description', 'price', 'cost', 'category', 'category_name', 'unit', 'created_at', 'inventory_stock', 'inventory_reorder_level']

    def get_inventory_stock(self, obj):
        try:
            return obj.inventory.quantity_in_stock
        except:
            return 0

    def get_inventory_reorder_level(self, obj):
        try:
            return obj.inventory.reorder_level
        except:
            return 10

    def validate_name(self, value):
        """
        Validate product name for case-insensitive uniqueness
        """
        if not value:
            raise serializers.ValidationError("Product name is required.")

        # Strip whitespace and check for case-insensitive uniqueness
        name = value.strip()
        existing_products = Product.objects.filter(name__iexact=name)

        # Exclude current instance if updating
        if self.instance:
            existing_products = existing_products.exclude(pk=self.instance.pk)

        if existing_products.exists():
            raise serializers.ValidationError("Product already registered.")

        return name

class CategorySerializer(serializers.ModelSerializer):
    products_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ['id', 'name', 'description', 'created_at', 'updated_at', 'products_count']

    def get_products_count(self, obj):
        return obj.products.count()

class InventorySerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = Inventory
        fields = ['id', 'product', 'product_name', 'quantity_in_stock', 'reorder_level', 'last_updated']

class SaleItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    subtotal = serializers.ReadOnlyField()

    class Meta:
        model = SaleItem
        fields = ['id', 'product', 'product_name', 'quantity', 'price', 'subtotal']

class SaleSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    employee_name = serializers.CharField(source='employee.username', read_only=True)
    items = SaleItemSerializer(many=True, read_only=True)

    class Meta:
        model = Sale
        fields = [
            'id', 'customer', 'customer_name', 'employee', 'employee_name',
            'subtotal', 'vat_rate', 'vat_amount', 'total', 'date', 'status',
            'payment_method', 'notes', 'items'
        ]
        read_only_fields = ['subtotal', 'vat_amount']

class ForecastSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_category = serializers.CharField(source='product.category', read_only=True)
    product_price = serializers.DecimalField(source='product.price', max_digits=10, decimal_places=2, read_only=True)
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)

    class Meta:
        model = Forecast
        fields = [
            'id', 'product', 'product_name', 'product_category', 'product_price',
            'forecast_date', 'end_date', 'period_type', 'predicted_quantity',
            'predicted_revenue', 'confidence_level', 'confidence_lower',
            'confidence_upper', 'model_used', 'accuracy', 'created_by',
            'created_by_username', 'created_at', 'updated_at'
        ]
        read_only_fields = ['predicted_revenue', 'created_by', 'created_at', 'updated_at']

class ForecastGenerationSerializer(serializers.Serializer):
    """Serializer for forecast generation requests"""
    product_id = serializers.IntegerField()
    periods = serializers.IntegerField(min_value=1, max_value=24, default=6)
    period_type = serializers.ChoiceField(
        choices=['weekly', 'monthly', 'quarterly'],
        default='monthly'
    )
    model_type = serializers.ChoiceField(
        choices=['arima', 'exponential_smoothing', 'moving_average', 'linear_trend'],
        default='arima'
    )

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email']


class PermissionSerializer(serializers.ModelSerializer):
    content_type_name = serializers.CharField(source='content_type.model', read_only=True)

    class Meta:
        model = Permission
        fields = ['id', 'name', 'codename', 'content_type', 'content_type_name']


class RoleSerializer(serializers.ModelSerializer):
    permissions = PermissionSerializer(many=True, read_only=True)
    permissions_count = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = ['id', 'name', 'display_name', 'description', 'permissions', 'permissions_count', 'created_at']

    def get_permissions_count(self, obj):
        return obj.permissions.count()


class UserProfileSerializer(serializers.ModelSerializer):
    role = RoleSerializer(read_only=True)
    role_name = serializers.CharField(read_only=True)
    role_display_name = serializers.CharField(read_only=True)
    user_username = serializers.CharField(source='user.username', read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)
    user_full_name = serializers.SerializerMethodField()

    class Meta:
        model = UserProfile
        fields = [
            'id', 'user', 'user_username', 'user_email', 'user_full_name',
            'role', 'role_name', 'role_display_name', 'phone', 'department',
            'hire_date', 'is_active', 'created_at', 'updated_at'
        ]

    def get_user_full_name(self, obj):
        return f"{obj.user.first_name} {obj.user.last_name}".strip()


class UserWithRoleSerializer(serializers.ModelSerializer):
    profile = UserProfileSerializer(read_only=True)
    role = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'is_active', 'is_staff', 'is_superuser', 'date_joined',
            'profile', 'role'
        ]

    def get_role(self, obj):
        try:
            profile = obj.profile
            if profile.role:
                return {
                    'id': profile.role.id,
                    'name': profile.role.name,
                    'display_name': profile.role.display_name
                }
        except UserProfile.DoesNotExist:
            pass
        return None


class ExpenseSerializer(serializers.ModelSerializer):
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    category_display = serializers.CharField(source='get_category_display', read_only=True)

    class Meta:
        model = Expense
        fields = [
            'id', 'description', 'amount', 'category', 'category_display',
            'date', 'receipt_number', 'vendor', 'notes',
            'created_by', 'created_by_name', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    role_id = serializers.IntegerField(write_only=True, required=False)

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name', 'password', 'role_id']

    def create(self, validated_data):
        role_id = validated_data.pop('role_id', None)
        password = validated_data.pop('password')

        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()

        # Create user profile with role if provided
        profile = UserProfile.objects.create(user=user)
        if role_id:
            try:
                role = Role.objects.get(id=role_id)
                profile.role = role
                profile.save()
            except Role.DoesNotExist:
                pass

        return user
