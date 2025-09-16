from rest_framework import serializers
from django.db.models import Sum
from .models import (
    Product,
    ProductVariant,
    Category,
    ProductType,
    Attribute,
    AttributeValue,
    ProductLabel,
    ProductImage,
    StockAlert,
    Discount,
    ProductReview,
    Wishlist,
    ProductView,
    ProductBundle,
    ProductBundleItem,
)

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'slug']

class ProductTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductType
        fields = ['id', 'name']

class AttributeValueSerializer(serializers.ModelSerializer):
    class Meta:
        model = AttributeValue
        fields = ['id', 'attribute', 'value']

class AttributeSerializer(serializers.ModelSerializer):
    values = AttributeValueSerializer(source='attributevalue_set', many=True, read_only=True)

    class Meta:
        model = Attribute
        fields = ['id', 'name', 'values']

class ProductLabelSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductLabel
        fields = ['id', 'name', 'slug', 'color']

class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ['id', 'image', 'alt_text', 'is_default']

class ProductVariantSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariant
        fields = '__all__'

    def validate_sku(self, value):
        if ProductVariant.objects.filter(sku=value).exclude(id=self.instance.id if self.instance else None).exists():
            raise serializers.ValidationError("SKU must be unique.")
        return value

class ProductSerializer(serializers.ModelSerializer):
    variants = ProductVariantSerializer(many=True, read_only=True, source='productvariant_set')
    images = ProductImageSerializer(many=True, read_only=True, source='productimage_set')
    category = CategorySerializer(read_only=True)
    label = ProductLabelSerializer(read_only=True)
    total_stock = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = "__all__"

    def get_total_stock(self, obj):
        return obj.productvariant_set.aggregate(total=Sum('stock'))['total'] or 0

class ProductSimpleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ['id', 'name', 'slug']

class ProductVariantCompactSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariant
        fields = ['id', 'sku', 'price', 'stock']

class StockAlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = StockAlert
        fields = ['id', 'variant', 'threshold', 'is_active']

class DiscountSerializer(serializers.ModelSerializer):
    class Meta:
        model = Discount
        fields = [
            'id', 'name', 'code', 'amount', 'is_percentage',
            'active', 'start_date', 'end_date', 'products', 'variants'
        ]

    def validate(self, data):
        start = data.get('start_date')
        end = data.get('end_date')
        if start and end and end < start:
            raise serializers.ValidationError("End date must be after start date.")
        return data

class ProductReviewSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductReview
        fields = ['id', 'product', 'user', 'rating', 'review', 'is_approved', 'created_at']

class WishlistSerializer(serializers.ModelSerializer):
    class Meta:
        model = Wishlist
        fields = ['id', 'user', 'variant', 'created_at']

class ProductViewSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductView
        fields = ['id', 'product', 'user', 'session_key', 'ip_address', 'created_at']

class ProductVariantSimpleSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductVariant
        fields = ['id', 'sku', 'product', 'color', 'size', 'price']

class ProductBundleItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductBundleItem
        fields = ['id', 'bundle', 'product', 'quantity']

class ProductBundleSerializer(serializers.ModelSerializer):
    items = ProductBundleItemSerializer(many=True, read_only=True, source='productbundleitem_set')

    class Meta:
        model = ProductBundle
        fields = ['id', 'name', 'price', 'is_active', 'items']

class ProductBundleCreateUpdateSerializer(serializers.ModelSerializer):
    items = ProductBundleItemSerializer(many=True)

    class Meta:
        model = ProductBundle
        fields = ['name', 'price', 'is_active', 'items']

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        bundle = ProductBundle.objects.create(**validated_data)
        for item in items_data:
            ProductBundleItem.objects.create(bundle=bundle, **item)
        return bundle

    def update(self, instance, validated_data):
        items_data = validated_data.pop('items', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()

        if items_data is not None:
            instance.items.all().delete()
            for item in items_data:
                ProductBundleItem.objects.create(bundle=instance, **item)
        return instance
