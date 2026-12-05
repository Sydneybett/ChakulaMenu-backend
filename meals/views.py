from django.db import IntegrityError
from rest_framework import viewsets
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from .models import Staff, FoodItem, MealLog
from .serializers import StaffSerializer, FoodItemSerializer, MealLogSerializer


class StaffViewSet(viewsets.ModelViewSet):
    queryset = Staff.objects.none()
    serializer_class = StaffSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Staff.objects.filter(owner=self.request.user, is_active=True).order_by('name')

    def perform_create(self, serializer):
        try:
            serializer.save(owner=self.request.user)
        except IntegrityError:
            raise ValidationError({'name': 'You already have a staff member with this name.'})

    def perform_update(self, serializer):
        try:
            serializer.save(owner=self.request.user)
        except IntegrityError:
            raise ValidationError({'name': 'You already have a staff member with this name.'})


class FoodItemViewSet(viewsets.ModelViewSet):
    queryset = FoodItem.objects.none()
    serializer_class = FoodItemSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return FoodItem.objects.filter(owner=self.request.user).order_by('id')

    def perform_create(self, serializer):
        try:
            serializer.save(owner=self.request.user)
        except IntegrityError:
            raise ValidationError({'name': 'You already have a food item with this name.'})

    def perform_update(self, serializer):
        try:
            serializer.save(owner=self.request.user)
        except IntegrityError:
            raise ValidationError({'name': 'You already have a food item with this name.'})


class MealLogViewSet(viewsets.ModelViewSet):
    queryset = MealLog.objects.none()
    serializer_class = MealLogSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return (
            MealLog.objects.filter(recorded_by=self.request.user)
            .select_related('staff', 'food_item', 'recorded_by')
            .order_by('-date', '-created_at')
        )

    def _validate_ownership(self, serializer):
        staff = serializer.validated_data.get('staff')
        food_item = serializer.validated_data.get('food_item')
        if staff and staff.owner_id != self.request.user.id:
            raise PermissionDenied('You cannot log meals for another seller staff member.')
        if food_item and food_item.owner_id != self.request.user.id:
            raise PermissionDenied('You cannot use another seller menu item.')

    def perform_create(self, serializer):
        self._validate_ownership(serializer)
        serializer.save(recorded_by=self.request.user)

    def perform_update(self, serializer):
        self._validate_ownership(serializer)
        serializer.save(recorded_by=self.request.user)
