from django.contrib import admin
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from meals.views import StaffViewSet, FoodItemViewSet, MealLogViewSet
from meals.auth_views import register_seller, verify_email, confirm_link, custom_login, forgot_password, reset_password, admin_sellers_list, admin_toggle_seller

router = DefaultRouter()
router.register(r'staff', StaffViewSet)
router.register(r'menu', FoodItemViewSet)
router.register(r'logs', MealLogViewSet)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/login/', custom_login),
    path('api/admin/sellers/', admin_sellers_list),
    path('api/admin/sellers/<int:user_id>/toggle/', admin_toggle_seller),
    path('api/register/', register_seller),
    path('api/verify-email/', verify_email),
    path('api/confirm-link/', confirm_link),
    path('api/forgot-password/', forgot_password),
    path('api/reset-password/', reset_password),
    path('api/', include(router.urls)),
]
