from rest_framework import serializers
from .models import Lead, Product


class ProductSerializer(serializers.ModelSerializer):
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    price = serializers.DecimalField(
        source='active_price', max_digits=10, decimal_places=2, read_only=True
    )

    class Meta:
        model = Product
        fields = [
            'id',
            'name',
            'category',
            'category_display',
            'unit',
            'norm_per_ha',
            'price',
            'in_stock',
        ]


class LeadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lead
        fields = ['id', 'client_name', 'phone', 'product', 'area_ha', 'status', 'created_at']
        read_only_fields = ['id', 'status', 'created_at']

    def to_internal_value(self, data):
        mutable_data = dict(data)
        if 'product' not in mutable_data and 'comment' in mutable_data:
            mutable_data['product'] = mutable_data['comment']
        if 'area_ha' not in mutable_data and 'area' in mutable_data:
            mutable_data['area_ha'] = mutable_data['area'] or 0
        return super().to_internal_value(mutable_data)
