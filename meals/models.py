from django.db import models
from django.conf import settings
from django.utils import timezone


class Staff(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name='staff_members')
    name = models.CharField(max_length=100)
    role = models.CharField(max_length=100, blank=True, default="Staff")
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['owner', 'name'], name='unique_staff_per_owner'),
        ]

    def __str__(self):
        return self.name


class FoodItem(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name='food_items')
    name = models.CharField(max_length=100)
    price = models.DecimalField(max_digits=8, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['owner', 'name'], name='unique_food_per_owner'),
        ]

    def __str__(self):
        return f"{self.name} ({self.price}/=)"


class MealLog(models.Model):
    PAYMENT_CHOICES = [
        ('CASH', 'Cash'),
        ('TILL', 'M-Pesa Till'),
        ('DEDUCTION', 'Salary Deduction'),
        ('FREE', 'Free Staff Meal'),
    ]

    date = models.DateField(default=timezone.localdate, db_index=True)
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE, related_name='meals')
    food_item = models.ForeignKey(FoodItem, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
    rate = models.DecimalField(max_digits=8, decimal_places=2)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_CHOICES, default='CASH')
    is_paid = models.BooleanField(default=False, db_index=True)
    recorded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.rate:
            self.rate = self.food_item.price
        self.total_amount = self.quantity * self.rate
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.date} - {self.staff.name} - {self.quantity}x {self.food_item.name}"


class SellerProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='seller_profile')
    full_name = models.CharField(max_length=150)
    id_number = models.CharField(max_length=30, unique=True)
    phone_number = models.CharField(max_length=25)
    verification_code = models.CharField(max_length=6, blank=True)
    confirmation_token = models.CharField(max_length=64, blank=True, default='')
    is_verified = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.full_name} (ID: {self.id_number})"
