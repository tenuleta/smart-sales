from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db.models import Count
from .models import Category, Product
from .serializers import CategorySerializer
from .permissions import IsManagerOrAdminRole


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.annotate(products_count=Count('products')).all()
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        """
        Instantiates and returns the list of permissions that this view requires.
        Only Manager and Admin can create, update, or delete categories.
        All authenticated users can view categories.
        """
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            permission_classes = [IsManagerOrAdminRole]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]

    def destroy(self, request, *args, **kwargs):
        """
        Override destroy method to check if category has products.
        Cannot delete a category that has products assigned to it.
        """
        category = self.get_object()
        
        # Check if category has products
        if category.products.exists():
            return Response({
                'error': 'Cannot delete category',
                'message': f'Category "{category.name}" has {category.products.count()} products assigned to it. Please reassign or remove these products before deleting the category.',
                'products_count': category.products.count()
            }, status=status.HTTP_400_BAD_REQUEST)
        
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['get'])
    def products(self, request, pk=None):
        """
        Get all products in this category
        """
        category = self.get_object()
        products = category.products.all()
        
        # Import here to avoid circular imports
        from .serializers import ProductSerializer
        serializer = ProductSerializer(products, many=True)
        
        return Response({
            'category': CategorySerializer(category).data,
            'products': serializer.data,
            'count': products.count()
        })

    @action(detail=False, methods=['get'])
    def with_counts(self, request):
        """
        Get all categories with product counts
        """
        categories = Category.objects.annotate(
            products_count=Count('products')
        ).order_by('name')
        
        serializer = self.get_serializer(categories, many=True)
        return Response(serializer.data)
