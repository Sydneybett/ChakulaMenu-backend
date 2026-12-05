from rest_framework import serializers
from .models import Staff, FoodItem, MealLog


class StaffSerializer(serializers.ModelSerializer):
    class Meta:
        model = Staff
        fields = '__all__'


class FoodItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = FoodItem
        fields = '__all__'


class MealLogSerializer(serializers.ModelSerializer):
    staff_name = serializers.ReadOnlyField(source='staff.name')
    food_name = serializers.ReadOnlyField(source='food_item.name')
    seller_name = serializers.ReadOnlyField(source='recorded_by.username')

    class Meta:
        model = MealLog
        fields = [
            'id', 'date', 'staff', 'staff_name',
            'food_item', 'food_name', 'quantity',
            'rate', 'total_amount', 'payment_method',
            'is_paid', 'seller_name', 'created_at'
        ]
        read_only_fields = ['total_amount', 'seller_name']
