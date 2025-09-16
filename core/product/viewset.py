from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser, IsAuthenticatedOrReadOnly
from .models import ProductBundle
from .serializers import (
    ProductBundleSerializer,
    ProductBundleCreateUpdateSerializer,
)

class ProductBundleViewSet(viewsets.ModelViewSet):
    queryset = ProductBundle.objects.all()
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return ProductBundleCreateUpdateSerializer
        return ProductBundleSerializer

    def perform_create(self, serializer):
        serializer.save()

    def perform_update(self, serializer):
        serializer.save()
