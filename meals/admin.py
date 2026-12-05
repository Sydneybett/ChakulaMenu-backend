from django.contrib import admin

# Register your models here.

from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin

_User = get_user_model()

@admin.action(description="Approve selected sellers")
def approve_sellers(modeladmin, request, queryset):
    queryset.update(is_active=True)

if admin.site.is_registered(_User):
    admin.site.unregister(_User)

@admin.register(_User)
class SellerApprovalAdmin(UserAdmin):
    list_display = ("username", "email", "is_active", "is_staff", "date_joined")
    list_filter = ("is_active", "is_staff")
    actions = [approve_sellers]

from meals.models import SellerProfile

@admin.action(description="Approve selected sellers")
def approve_seller_profiles(modeladmin, request, queryset):
    from meals.auth_views import send_mail_async, _safe_frontend_url
    login_url = _safe_frontend_url('')
    for profile in queryset.select_related("user"):
        if not profile.user.is_active:
            profile.user.is_active = True
            profile.user.save(update_fields=["is_active"])
            if profile.user.email:
                send_mail_async(
                    'ChakulaMenu - Seller Account Approved!',
                    f'Hello {profile.full_name},\n\nYour ChakulaMenu seller account has been approved by the admin.\n\nYou can now log in and start recording meals at:\n{login_url}\n\nWelcome to ChakulaMenu!',
                    profile.user.email
                )

if admin.site.is_registered(SellerProfile):
    admin.site.unregister(SellerProfile)

@admin.register(SellerProfile)
class SellerProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "get_email", "id_number", "phone_number", "is_verified", "is_approved")
    list_filter = ("is_verified", "user__is_active")
    search_fields = ("full_name", "id_number", "phone_number", "user__email")
    actions = [approve_seller_profiles]

    @admin.display(description="Email", ordering="user__email")
    def get_email(self, obj):
        return obj.user.email

    @admin.display(boolean=True, description="Admin Approved", ordering="user__is_active")
    def is_approved(self, obj):
        return obj.user.is_active
