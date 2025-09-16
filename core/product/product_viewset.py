from django.core.cache import cache
from django.db.models import Q
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from rest_framework import viewsets, filters, permissions, throttling
from rest_framework.throttling import AnonRateThrottle
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from .models import (
    Product,
    ProductVariant,
    Category,
    ProductImage,
    Discount,
    Wishlist,
    ProductReview,
    ProductBundle,
)
from .serializers import (
    ProductSerializer,
    ProductVariantSerializer,
    CategorySerializer,
    ProductImageSerializer,
    DiscountSerializer,
    WishlistSerializer,
    ProductReviewSerializer,
    ProductBundleSerializer,
    ProductBundleCreateUpdateSerializer,
)


class IsAdminOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user and request.user.is_staff

class IsOwnerOrReadOnly(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.user == request.user

class StandardResultsSetPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100

class ProductViewThrottle(throttling.UserRateThrottle):
    scope = 'product_view'

class ProductViewSet(viewsets.ModelViewSet):
    def get_queryset(self):
        queryset = Product.objects.all()
        label = self.request.query_params.get('label')
        label_slug = self.request.query_params.get('label_slug')
        label_name = self.request.query_params.get('label_name')

        if label:
            queryset = queryset.filter(variants__labels__id=label)
        if label_slug:
            queryset = queryset.filter(variants__labels__slug=label_slug)
        if label_name:
            queryset = queryset.filter(variants__labels__name__icontains=label_name)

        return queryset

    serializer_class = ProductSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category', 'product_type']
    search_fields = ['name', 'slug', 'description']
    ordering_fields = ['name', 'base_price', 'created_at']
    ordering = ['name']
    pagination_class = StandardResultsSetPagination
    throttle_classes = [ProductViewThrottle, AnonRateThrottle]

    #Set Cahce Otomatis
    @method_decorator(cache_page(60 * 5, key_prefix='product_list'))
    @method_decorator(cache_page(60 * 5, key_prefix='product_detail'), name='retrieve')
    
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save()
        cache.delete_pattern("views.decorators.cache.cache_page.*product_list*")
        cache.delete_pattern("views.decorators.cache.cache_page.*product_detail*")

    def perform_update(self, serializer):
        serializer.save()
        cache.delete_pattern("views.decorators.cache.cache_page.*product_list*")
        cache.delete_pattern("views.decorators.cache.cache_page.*product_detail*")

    def perform_destroy(self, instance):
        instance.delete()
        cache.delete_pattern("views.decorators.cache.cache_page.*product_list*")
        cache.delete_pattern("views.decorators.cache.cache_page.*product_detail*")

class ProductVariantViewSet(viewsets.ModelViewSet):
    queryset = ProductVariant.objects.all()
    serializer_class = ProductVariantSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['product', 'is_preorder']
    search_fields = ['sku']
    ordering_fields = ['price', 'stock']
    pagination_class = StandardResultsSetPagination

class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [filters.SearchFilter]
    search_fields = ['name']
    pagination_class = StandardResultsSetPagination

class ProductImageViewSet(viewsets.ModelViewSet):
    queryset = ProductImage.objects.all()
    serializer_class = ProductImageSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['product', 'is_default']
    pagination_class = StandardResultsSetPagination

class DiscountViewSet(viewsets.ModelViewSet):
    queryset = Discount.objects.all()
    serializer_class = DiscountSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['active']
    search_fields = ['name', 'code']
    pagination_class = StandardResultsSetPagination

class WishlistThrottle(throttling.UserRateThrottle):
    scope = 'wishlist'

class WishlistViewSet(viewsets.ModelViewSet):
    throttle_classes = [WishlistThrottle, AnonRateThrottle]
    queryset = Wishlist.objects.all()
    serializer_class = WishlistSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['user']
    pagination_class = StandardResultsSetPagination

    @method_decorator(cache_page(60 * 5, key_prefix='wishlist_list'))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
        cache.delete_pattern("views.decorators.cache.cache_page.*wishlist_list*")

    def perform_update(self, serializer):
        serializer.save()
        cache.delete_pattern("views.decorators.cache.cache_page.*wishlist_list*")

    def perform_destroy(self, instance):
        instance.delete()
        cache.delete_pattern("views.decorators.cache.cache_page.*wishlist_list*")

class ReviewThrottle(throttling.UserRateThrottle):
    scope = 'review'

class ProductReviewViewSet(viewsets.ModelViewSet):
    throttle_classes = [ReviewThrottle, AnonRateThrottle]
    queryset = ProductReview.objects.all()
    serializer_class = ProductReviewSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['product', 'user', 'is_approved']
    pagination_class = StandardResultsSetPagination

    @method_decorator(cache_page(60 * 5, key_prefix='review_list'))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
        cache.delete_pattern("views.decorators.cache.cache_page.*review_list*")

    def perform_update(self, serializer):
        serializer.save()
        cache.delete_pattern("views.decorators.cache.cache_page.*review_list*")

    def perform_destroy(self, instance):
        instance.delete()
        cache.delete_pattern("views.decorators.cache.cache_page.*review_list*")

class ProductBundleViewSet(viewsets.ModelViewSet):
    queryset = ProductBundle.objects.all()
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    search_fields = ['name']
    # removed filterset_fields that referred to non-existent model field
    pagination_class = StandardResultsSetPagination

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return ProductBundleCreateUpdateSerializer
        return ProductBundleSerializer

    @method_decorator(cache_page(60 * 5, key_prefix='bundle_list'))
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    def perform_create(self, serializer):
        serializer.save()
        cache.delete_pattern("views.decorators.cache.cache_page.*bundle_list*")

    def perform_update(self, serializer):
        serializer.save()
        cache.delete_pattern("views.decorators.cache.cache_page.*bundle_list*")

    def perform_destroy(self, instance):
        instance.delete()
        cache.delete_pattern("views.decorators.cache.cache_page.*bundle_list*")
