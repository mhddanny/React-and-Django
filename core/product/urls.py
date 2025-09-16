from django.urls import path
from .product_viewset import (
    ProductViewSet,
    ProductVariantViewSet,
    CategoryViewSet,
    ProductImageViewSet,
    DiscountViewSet,
    WishlistViewSet,
    ProductReviewViewSet,
)

product_list = ProductViewSet.as_view({
    'get': 'list',
    'post': 'create'
})
product_detail = ProductViewSet.as_view({
    'get': 'retrieve',
    'put': 'update',
    'patch': 'partial_update',
    'delete': 'destroy'
})

variant_list = ProductVariantViewSet.as_view({
    'get': 'list',
    'post': 'create'
})
variant_detail = ProductVariantViewSet.as_view({
    'get': 'retrieve',
    'put': 'update',
    'patch': 'partial_update',
    'delete': 'destroy'
})

category_list = CategoryViewSet.as_view({
    'get': 'list',
    'post': 'create'
})
category_detail = CategoryViewSet.as_view({
    'get': 'retrieve',
    'put': 'update',
    'patch': 'partial_update',
    'delete': 'destroy'
})

discount_list = DiscountViewSet.as_view({
    'get': 'list',
    'post': 'create'
})
discount_detail = DiscountViewSet.as_view({
    'get': 'retrieve',
    'put': 'update',
    'patch': 'partial_update',
    'delete': 'destroy'
})

wishlist_list = WishlistViewSet.as_view({
    'get': 'list',
    'post': 'create'
})
wishlist_detail = WishlistViewSet.as_view({
    'get': 'retrieve',
    'delete': 'destroy'
})

review_list = ProductReviewViewSet.as_view({
    'get': 'list',
    'post': 'create'
})
review_detail = ProductReviewViewSet.as_view({
    'get': 'retrieve',
    'put': 'update',
    'patch': 'partial_update',
    'delete': 'destroy'
})

image_list = ProductImageViewSet.as_view({
    'get': 'list',
    'post': 'create'
})
image_detail = ProductImageViewSet.as_view({
    'get': 'retrieve',
    'put': 'update',
    'patch': 'partial_update',
    'delete': 'destroy'
})

urlpatterns = [
    path('products/', product_list, name='product-list'),
    path('products/<int:pk>/', product_detail, name='product-detail'),

    path('variants/', variant_list, name='variant-list'),
    path('variants/<int:pk>/', variant_detail, name='variant-detail'),

    path('categories/', category_list, name='category-list'),
    path('categories/<int:pk>/', category_detail, name='category-detail'),

    path('discounts/', discount_list, name='discount-list'),
    path('discounts/<int:pk>/', discount_detail, name='discount-detail'),

    path('wishlist/', wishlist_list, name='wishlist-list'),
    path('wishlist/<int:pk>/', wishlist_detail, name='wishlist-detail'),

    path('reviews/', review_list, name='review-list'),
    path('reviews/<int:pk>/', review_detail, name='review-detail'),

    path('images/', image_list, name='image-list'),
    path('images/<int:pk>/', image_detail, name='image-detail'),
]
