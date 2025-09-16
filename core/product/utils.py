from decimal import Decimal
from django.core.exceptions import ValidationError
from django.utils.text import slugify
from PIL import Image
import uuid


# Barcode generator moved to utils to prevent circular import
def generate_unique_barcode():
    from .models import ProductVariant
    while True:
        barcode = str(uuid.uuid4().int)[:13]
        if not ProductVariant.objects.filter(barcode=barcode).exists():
            return barcode
        
def generate_unique_slug(instance, field, slug_field):
    base_slug = slugify(getattr(instance, field))
    slug = f"{base_slug}-{uuid.uuid4().hex[:6]}"
    ModelClass = instance.__class__
    while ModelClass.objects.filter(**{slug_field: slug}).exists():
        slug = f"{base_slug}-{uuid.uuid4().hex[:6]}"
    return slug

# Helper for discount calculation
def apply_discount(price: Decimal, discount):
    if not discount:
        return price
    if discount.discount_type == 'percentage':
        return price * (Decimal(1) - (discount.value / Decimal(100)))
    elif discount.discount_type == 'fixed':
        return max(Decimal(0), price - discount.value)
    return price

# Helper to generate unique SKU
def generate_unique_sku(product_slug, color=None, size=None):
    base_parts = [product_slug.upper()[:30]]
    if color:
        base_parts.append(slugify(color).upper())
    if size:
        base_parts.append(slugify(size).upper())
    base_sku = "-".join(base_parts)
    sku = base_sku
    counter = 1
    from .models import ProductVariant
    while ProductVariant.objects.filter(sku=sku).exists():
        sku = f"{base_sku}-{counter}"
        counter += 1
    return sku
