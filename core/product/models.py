from decimal import Decimal
from django.db import models
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.utils.text import slugify
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.conf import settings
from functools import lru_cache
from PIL import Image

import uuid
import os

from .utils import (
    generate_unique_barcode,
    generate_unique_slug,
    apply_discount,
    generate_unique_sku,
    )

# Example improvement for ProductImage validation
def validate_image_size(image_field):
    try:
        img = Image.open(image_field)
        if img.size[0] > 3000 or img.size[1] > 3000:
            raise ValidationError("Image resolution too large (max 3000x3000)")
    except Exception:
        raise ValidationError("Invalid image file")

class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

class SoftDeleteModel(models.Model):
    is_deleted = models.BooleanField(default=False, db_index=True)

    class Meta:
        abstract = True

    def soft_delete(self):
        self.is_deleted = True
        self.save()

    def restore(self):
        self.is_deleted = False
        self.save()

class Category(TimeStampedModel):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True, blank=True, db_index=True)

    class Meta:
        verbose_name_plural = 'Categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(self, 'name', 'slug')
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class ProductType(TimeStampedModel):
    name = models.CharField(max_length=100)

    def __str__(self):
        return self.name

class Attribute(TimeStampedModel):
    name = models.CharField(max_length=50)

    def __str__(self):
        return self.name

class AttributeValue(TimeStampedModel):
    attribute = models.ForeignKey(Attribute, on_delete=models.CASCADE, related_name="values")
    value = models.CharField(max_length=100)

    def __str__(self):
        return f"{self.attribute.name}: {self.value}"

class ProductLabel(models.Model):
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(unique=True, blank=True)
    color = models.CharField(max_length=20, default='gray', help_text="Warna badge di UI, misalnya: red, green, blue")

    class Meta:
        verbose_name = "Product Label"
        verbose_name_plural = "Product Labels"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

class ProductManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)

    def with_deleted(self):
        return super().get_queryset()

    def only_deleted(self):
        return super().get_queryset().filter(is_deleted=True)

class Product(TimeStampedModel, SoftDeleteModel):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True, blank=True, db_index=True)
    description = models.TextField(blank=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True)
    product_type = models.ForeignKey(ProductType, on_delete=models.SET_NULL, null=True)
    base_price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    weight = models.DecimalField(max_digits=6, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))], help_text="Berat dalam gram")
    width = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    height = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    length = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    attributes = models.ManyToManyField(Attribute, blank=True)

    objects = ProductManager()  # hanya produk aktif
    all_objects = models.Manager()  # akses semua, termasuk yang soft deleted

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(self, 'name', 'slug')
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

# Audit indexing on ManyToMany relationships
# Adding through model with explicit indexing and query optimizations
class ProductVariantQuerySet(models.QuerySet):
    def with_related(self):
        return self.select_related("product", "color", "size").prefetch_related("labels", "variant_attributes__attribute_value")

class ProductVariantAttribute(models.Model):
    variant = models.ForeignKey("ProductVariant", on_delete=models.CASCADE, related_name="variant_attributes", db_index=True)
    attribute_value = models.ForeignKey("AttributeValue", on_delete=models.CASCADE, db_index=True)
    extra_info = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["variant", "attribute_value"], name="unique_variant_attribute")
        ]
        indexes = [
            models.Index(fields=["variant"]),
            models.Index(fields=["attribute_value"])
        ]

    def __str__(self):
        return f"{self.variant.sku} - {self.attribute_value} ({self.extra_info or '-'})"

class ProductVariant(TimeStampedModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    sku = models.CharField(max_length=100, unique=True, blank=True, db_index=True)
    barcode = models.CharField(max_length=64, blank=True, null=True, unique=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    is_preorder = models.BooleanField(default=False)
    preorder_note = models.CharField(max_length=255, blank=True, help_text="Contoh: Pengiriman 7 hari setelah pemesanan")
    color = models.ForeignKey(
        AttributeValue,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='color_variants',
        limit_choices_to={'attribute__name__iexact': 'Warna'}
    )
    size = models.ForeignKey(
        AttributeValue,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='size_variants',
        limit_choices_to={'attribute__name__iexact': 'Ukuran'}
    )
    attributes = models.ManyToManyField(
        "AttributeValue",
        blank=True,
        related_name='additional_attributes'
    )
    labels = models.ManyToManyField(
        "ProductLabel",
        blank=True,
        related_name="variants"
    )
    weight = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    width = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    height = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    length = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)

    objects = ProductVariantQuerySet.as_manager()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['product', 'color', 'size'], name='unique_product_color_size')
        ]
        indexes = [
            models.Index(fields=["product"]),
            models.Index(fields=["sku"]),
            models.Index(fields=["barcode"])
        ]

    def get_variant_attributes(self):
        return self.variant_attributes.select_related("attribute_value")

    @property
    @lru_cache(maxsize=1)
    def labels_display(self):
        return [label.name for label in self.labels.all()]

    @property
    @lru_cache(maxsize=1)
    def attributes_display(self):
        return [attr.value for attr in self.attributes.all()]

    @property
    @lru_cache(maxsize=1)
    def full_display(self):
        labels = ", ".join(self.labels_display) if self.labels_display else "-"
        attributes = ", ".join(self.attributes_display) if self.attributes_display else "-"
        return f"Labels: {labels} | Attributes: {attributes}"

    def save(self, *args, **kwargs):
        if not self.sku:
            self.sku = generate_unique_sku(
                self.product.slug,
                self.color.value if self.color else None,
                self.size.value if self.size else None
            )
        if not self.barcode:
            self.barcode = generate_unique_barcode()
        super().save(*args, **kwargs)

    @property
    def discounted_price(self):
        if hasattr(self, '_cached_discount'):
            return apply_discount(self.price, self._cached_discount)
        discount = self.product.discounts.filter(
            is_active=True,
            start_date__lte=timezone.now(),
            end_date__gte=timezone.now()
        ).first()
        self._cached_discount = discount
        return apply_discount(self.price, discount)

    def reserve_stock(self, quantity, reason="Reservation"):
        if quantity <= 0:
            raise ValidationError("Quantity must be positive.")
        if self.stock < quantity:
            raise ValidationError("Stock tidak cukup.")
        self.stock -= quantity
        self.save(update_fields=["stock"])
        StockLog.objects.create(variant=self, change=-quantity, reason=reason)

    def release_stock(self, quantity, reason="Release"):
        if quantity <= 0:
            raise ValidationError("Quantity must be positive.")
        self.stock += quantity
        self.save(update_fields=["stock"])
        StockLog.objects.create(variant=self, change=quantity, reason=reason)

    def set_stock(self, quantity, reason="Stock Adjustment"):
        if quantity < 0:
            raise ValidationError("Stock cannot be negative.")
        delta = quantity - self.stock
        self.stock = quantity
        self.save(update_fields=["stock"])
        StockLog.objects.create(variant=self, change=delta, reason=reason)

    def __str__(self):
        color = self.color.value if self.color else 'NoColor'
        size = self.size.value if self.size else 'NoSize'
        return f"{self.product.name} - {color} {size}"

    def get_applicable_discounts(self):
        now = timezone.now()
        return list(self.discounts.filter(active=True, start_date__lte=now, end_date__gte=now)) + \
               list(self.product.discounts.filter(active=True, start_date__lte=now, end_date__gte=now))

    def get_final_price(self):
        applicable_discounts = self.get_applicable_discounts()

        if not applicable_discounts:
            return self.price

        def calc_discount(d):
            return d.amount if not d.is_percentage else self.price * d.amount / Decimal('100')

        best_discount = max(applicable_discounts, key=calc_discount)
        discount_value = calc_discount(best_discount)

        final_price = self.price - discount_value
        return final_price if final_price > 0 else Decimal('0.00')

    def get_effective_field(self, field_name):
        return getattr(self, field_name) or getattr(self.product, field_name)

    @property
    def effective_weight(self):
        return self.get_effective_field("weight")

    @property
    def effective_width(self):
        return self.get_effective_field("width")

    @property
    def effective_height(self):
        return self.get_effective_field("height")

    @property
    def effective_length(self):
        return self.get_effective_field("length")

    def get_labels_display(self):
        return [label.name for label in self.labels.all()]

class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='product_images/')
    alt_text = models.CharField(max_length=255, blank=True)
    is_default = models.BooleanField(default=False)

    def clean(self):
        super().clean()
        if self.image:
            if self.image.size > 2 * 1024 * 1024:
                raise ValidationError("Ukuran gambar maksimal 2MB.")
            ext = os.path.splitext(self.image.name)[1].lower()
            if ext not in ['.jpg', '.jpeg', '.png']:
                raise ValidationError("Format gambar harus JPG atau PNG.")
            img = Image.open(self.image)
            if img.width < 500 or img.height < 500:
                raise ValidationError("Resolusi gambar minimal 500x500px.")

    def save(self, *args, **kwargs):
        self.full_clean()
        if self.is_default:
            ProductImage.objects.filter(product=self.product, is_default=True).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Image for {self.product.name}"

@receiver(post_delete, sender=ProductImage)
def delete_image_file(sender, instance, **kwargs):
    if instance.image:
        instance.image.delete(save=False)

class StockAlert(models.Model):
    variant = models.OneToOneField(ProductVariant, on_delete=models.CASCADE, related_name='stock_alert')
    threshold = models.PositiveIntegerField(default=5)
    is_active = models.BooleanField(default=True)

    @property
    def is_below_threshold(self):
        return self.variant.stock <= self.threshold

    def __str__(self):
        return f"Alert for {self.variant.sku} if stock ≤ {self.threshold}"

class StockLog(models.Model):
    variant = models.ForeignKey(ProductVariant, on_delete=models.CASCADE, related_name='stock_logs')
    change = models.IntegerField(help_text="Contoh: +10 untuk penambahan, -2 untuk pengurangan")
    reason = models.CharField(max_length=255, help_text="Contoh: Penjualan, Retur, Stok Opname")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.variant.sku}: {self.change} ({self.reason}) at {self.created_at.strftime('%Y-%m-%d %H:%M')}"

class Discount(models.Model):
    name = models.CharField(max_length=255)
    code = models.CharField(max_length=50, unique=True, help_text="Kode kupon jika diperlukan")
    amount = models.DecimalField(max_digits=10, decimal_places=2, help_text="Nominal atau persen tergantung tipe")
    is_percentage = models.BooleanField(default=True)
    active = models.BooleanField(default=True)
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()

    products = models.ManyToManyField('Product', blank=True, related_name='discounts')
    variants = models.ManyToManyField('ProductVariant', blank=True, related_name='discounts')

    @property
    def is_valid(self):
        now = timezone.now()
        return self.active and self.start_date <= now <= self.end_date

    def __str__(self):
        return f"{self.name} ({'%' if self.is_percentage else 'Rp'})"

    class Meta:
        ordering = ['-start_date']

class ProductReview(TimeStampedModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        choices=[(i, str(i)) for i in range(1, 6)]
    )
    comment = models.TextField(blank=True)
    is_approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['product', 'user'], name='unique_product_user_review')
        ]
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=["product"]),
            models.Index(fields=["user"]),
            models.Index(fields=["rating"])
        ]

    def __str__(self):
        return f"{self.user} rated {self.product.name} - {self.rating}⭐"

class Wishlist(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='wishlist')
    variant = models.ForeignKey(ProductVariant, on_delete=models.CASCADE, null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'variant'], name='unique_user_variant_wishlist')
        ]
        ordering = ['-created_at']
        verbose_name = "Wishlist Item"
        verbose_name_plural = "Wishlist"
        indexes = [
            models.Index(fields=["user"]),
            models.Index(fields=["variant"])
        ]

    def __str__(self):
        return f"{self.user} added {self.variant} to wishlist"

class ProductView(TimeStampedModel):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='views')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    session_key = models.CharField(max_length=40, null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        viewer = self.user or self.session_key or self.ip_address or "Anonymous"
        return f"{viewer} viewed {self.product.name} at {self.created_at.strftime('%Y-%m-%d %H:%M')}"

# Koleksion Product Premium
class ProductBundle(TimeStampedModel, SoftDeleteModel):
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, blank=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    is_active = models.BooleanField(default=True)

    # Optional: Anda bisa menambahkan kategori, gambar, label, dst jika perlu
    labels = models.ManyToManyField(ProductLabel, blank=True, related_name="bundles")

    class Meta:
        verbose_name = "Product Bundle"
        verbose_name_plural = "Product Bundles"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = generate_unique_slug(self, 'name', 'slug')
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def total_items(self):
        return sum(item.quantity for item in self.items.all())

    def get_variant_list(self):
        return [f"{item.variant} x{item.quantity}" for item in self.items.select_related("variant")]
    
class ProductBundleItem(models.Model):
    bundle = models.ForeignKey(ProductBundle, on_delete=models.CASCADE, related_name='items')
    variant = models.ForeignKey(ProductVariant, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['bundle', 'variant'], name='unique_bundle_variant')
        ]
        verbose_name = "Product Bundle Item"
        verbose_name_plural = "Product Bundle Items"
        indexes = [
            models.Index(fields=["bundle"]),
            models.Index(fields=["variant"])
        ]

    def __str__(self):
        return f"{self.variant} x{self.quantity} in {self.bundle.name}"

# Flash Sale Toko
# class FlashSale(models.Model):
#     product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='flash_sales')
#     variant = models.ForeignKey(ProductVariant, on_delete=models.CASCADE, null=True, blank=True)
#     price = models.DecimalField(max_digits=10, decimal_places=2)
#     stock_limit = models.PositiveIntegerField()
#     start_time = models.DateTimeField()
#     end_time = models.DateTimeField()

#     def is_active(self):
#         now = timezone.now()
#         return self.start_time <= now <= self.end_time and self.stock_limit > 0

#     def __str__(self):
#         return f"FlashSale for {self.product.name} ({self.variant})"
