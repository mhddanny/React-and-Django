from django.contrib import admin
from django.utils.html import format_html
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
    StockLog,
    Discount,
    ProductReview,
    Wishlist,
    ProductView,
    ProductBundle,
    ProductBundleItem,
    ProductVariantAttribute,
)

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1

class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1

class ProductVariantAttributeInline(admin.TabularInline):
    model = ProductVariantAttribute
    extra = 1

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'base_price', )
    list_filter = ('category', 'is_deleted')
    search_fields = ('name',)
    inlines = [ProductImageInline, ProductVariantInline]
    save_on_top = True
    autocomplete_fields = ('category',)
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)

class ExtraInfoFilter(admin.SimpleListFilter):
    title = 'Extra Info'
    parameter_name = 'extra_info'

    def lookups(self, request, model_admin):
        values = ProductVariantAttribute.objects.values_list('extra_info', flat=True).distinct()[:50]
        return [(v, v) for v in values if v]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(variant_attributes__extra_info=self.value())
        return queryset

class PriceRangeFilter(admin.SimpleListFilter):
    title = 'Price Range'
    parameter_name = 'price_range'

    def lookups(self, request, model_admin):
        return [
            ('low', 'Below 100k'),
            ('mid', '100k - 500k'),
            ('high', 'Above 500k'),
        ]

    def queryset(self, request, queryset):
        if self.value() == 'low':
            return queryset.filter(price__lt=100000)
        if self.value() == 'mid':
            return queryset.filter(price__gte=100000, price__lte=500000)
        if self.value() == 'high':
            return queryset.filter(price__gt=500000)
        return queryset

class StockRangeFilter(admin.SimpleListFilter):
    title = 'Stock Range'
    parameter_name = 'stock_range'

    def lookups(self, request, model_admin):
        return [
            ('low', 'Below 10'),
            ('mid', '10 - 50'),
            ('high', 'Above 50'),
        ]

    def queryset(self, request, queryset):
        if self.value() == 'low':
            return queryset.filter(stock__lt=10)
        if self.value() == 'mid':
            return queryset.filter(stock__gte=10, stock__lte=50)
        if self.value() == 'high':
            return queryset.filter(stock__gt=50)
        return queryset

@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ('sku', 'product', 'price', 'stock', 'stock_status', 'is_preorder', 'extra_attributes')
    list_filter = ('product', 'is_preorder', ExtraInfoFilter, PriceRangeFilter, StockRangeFilter)
    search_fields = ('sku', 'product__name', 'variant_attributes__extra_info')
    list_select_related = ('product',)
    autocomplete_fields = ('product',)
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-created_at',)
    inlines = [ProductVariantAttributeInline]

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.prefetch_related('variant_attributes__attribute_value')

    def extra_attributes(self, obj):
        return ", ".join([
            f"{va.attribute_value.value} ({va.extra_info})" if va.extra_info else va.attribute_value.value
            for va in obj.variant_attributes.all()
        ]) or "-"
    extra_attributes.short_description = "Extra Attributes"

    def stock_status(self, obj):
        if obj.stock <= 0:
            return format_html('<span style="color:red;">Habis</span>')
        elif obj.stock <= 10:
            return format_html('<span style="color:orange;">Menipis</span>')
        return format_html('<span style="color:green;">Aman</span>')
    stock_status.short_description = "Stock Status"

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    prepopulated_fields = {'slug': ('name',)}
    list_display = ('name', 'slug')
    search_fields = ('name',)

@admin.register(ProductType)
class ProductTypeAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)

@admin.register(Attribute)
class AttributeAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)

@admin.register(AttributeValue)
class AttributeValueAdmin(admin.ModelAdmin):
    list_display = ('attribute', 'value')
    list_filter = ('attribute',)
    search_fields = ('value',)

@admin.register(ProductLabel)
class ProductLabelAdmin(admin.ModelAdmin):
    prepopulated_fields = {'slug': ('name',)}
    list_display = ('name', 'color')
    search_fields = ('name',)

@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    list_display = ('product', 'is_default')
    list_filter = ('is_default',)
    autocomplete_fields = ('product',)

@admin.register(StockAlert)
class StockAlertAdmin(admin.ModelAdmin):
    list_display = ('variant', 'threshold', 'is_active')
    list_filter = ('is_active',)
    autocomplete_fields = ('variant',)
    search_fields = ('variant__sku',)

@admin.register(StockLog)
class StockLogAdmin(admin.ModelAdmin):
    list_display = ('variant', 'change', 'reason', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('variant__sku', 'reason')
    readonly_fields = ('created_at',)
    autocomplete_fields = ('variant',)
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)

@admin.register(Discount)
class DiscountAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'amount', 'is_percentage', 'active', 'start_date', 'end_date')
    list_filter = ('active', 'is_percentage', 'start_date', 'end_date')
    search_fields = ('name', 'code')
    ordering = ('-start_date',)

@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'rating', 'created_at', 'is_approved')
    list_filter = ('is_approved', 'rating')
    search_fields = ('product__name', 'user__username')
    readonly_fields = ('created_at',)
    autocomplete_fields = ('product', 'user')
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)

@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ('user', 'variant', 'created_at')
    search_fields = ('user__username', 'variant__sku')
    autocomplete_fields = ('user', 'variant')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)

class ProductBundleItemInline(admin.TabularInline):
    model = ProductBundleItem
    extra = 1

@admin.register(ProductBundle)
class ProductBundleAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'is_active')
    search_fields = ('name',)
    list_filter = ('is_active',)
    inlines = [ProductBundleItemInline]
    save_on_top = True
    ordering = ('-id',)

@admin.register(ProductView)
class ProductViewAdmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'created_at')
    search_fields = ('product__name', 'user__username')
    list_filter = ('created_at',)
    autocomplete_fields = ('product', 'user')
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)
    readonly_fields = ('created_at',)
