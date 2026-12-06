import os
from urllib.parse import urlparse
from rest_framework.decorators import throttle_classes
from rest_framework.throttling import AnonRateThrottle

class AuthBurstThrottle(AnonRateThrottle):
    scope = 'auth_burst'

def _safe_frontend_url(raw_url):
    default_url = os.environ.get('FRONTEND_URL', 'http://localhost:5173').rstrip('/')
    if not raw_url:
        return default_url
    parsed = urlparse(raw_url.strip())
    default_parsed = urlparse(default_url)
    allowed_origins = {
        ('http', 'localhost:5173'),
        ('http', '127.0.0.1:5173'),
        (default_parsed.scheme, default_parsed.netloc),
    }
    if (parsed.scheme, parsed.netloc) in allowed_origins:
        return f"{parsed.scheme}://{parsed.netloc}"
    return default_url

import threading
import random
import uuid
from urllib.parse import quote
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.conf import settings
from django.http import HttpResponse
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from .models import SellerProfile

User = get_user_model()


def send_mail_async(subject, message, recipient_email):
    def _worker():
        import json
        import urllib.request
        from django.conf import settings
        from django.core.mail import send_mail

        relay_url = os.environ.get("EMAIL_RELAY_URL", "").strip()
        brevo_key = os.environ.get("BREVO_API_KEY", "").strip()
        sender_email = getattr(settings, "EMAIL_HOST_USER", "") or "chakulamenu3@gmail.com"

        try:
            if relay_url:
                payload = json.dumps({
                    "to": recipient_email,
                    "subject": subject,
                    "body": message,
                    "secret": os.environ.get("EMAIL_RELAY_SECRET", ""),
                }).encode("utf-8")
                req = urllib.request.Request(
                    relay_url,
                    data=payload,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=15) as resp:
                    print(f"Email sent via HTTPS relay ({resp.status}) to {recipient_email}")
                return

            if brevo_key:
                payload = json.dumps({
                    "sender": {"name": "ChakulaMenu", "email": sender_email},
                    "to": [{"email": recipient_email}],
                    "subject": subject,
                    "textContent": message,
                }).encode("utf-8")
                req = urllib.request.Request(
                    "https://api.brevo.com/v3/smtp/email",
                    data=payload,
                    headers={
                        "api-key": brevo_key,
                        "Content-Type": "application/json",
                        "Accept": "application/json",
                    },
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=15) as resp:
                    print(f"Email sent via Brevo HTTPS API ({resp.status}) to {recipient_email}")
                return

            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [recipient_email],
                fail_silently=False,
            )
            print(f"Email sent via SMTP to {recipient_email}")
        except Exception as exc:
            print(f"Email delivery error for {recipient_email}: {exc}")

    import threading
    threading.Thread(target=_worker, daemon=True).start()


def generate_code():
    return f"{random.randint(100000, 999999)}"

@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AuthBurstThrottle])
def register_seller(request):
    full_name = request.data.get('full_name', '').strip()
    email = request.data.get('email', '').strip().lower()
    id_number = request.data.get('id_number', '').strip()
    phone_number = request.data.get('phone_number', '').strip()
    password = request.data.get('password', '')

    if not all([full_name, email, id_number, phone_number, password]):
        return Response({'error': 'All fields are required.'}, status=status.HTTP_400_BAD_REQUEST)

    existing_user = User.objects.filter(username__iexact=email).first() or User.objects.filter(email__iexact=email).first()
    if existing_user and existing_user.is_active:
        return Response({'error': 'An active account with this email already exists. Please log in.'}, status=status.HTTP_400_BAD_REQUEST)

    existing_id = SellerProfile.objects.filter(id_number=id_number).first()
    if existing_id and existing_id.user != existing_user:
        return Response({'error': 'This ID Number is already registered to another seller.'}, status=status.HTTP_400_BAD_REQUEST)

    code = generate_code()
    if existing_user:
        user = existing_user
        user.username = email
        user.email = email
        user.first_name = full_name
        user.set_password(password)
        user.is_active = False
        user.save()
    else:
        user = User.objects.create_user(username=email, email=email, password=password, first_name=full_name, is_active=False)

    SellerProfile.objects.update_or_create(
        user=user,
        defaults={
            'full_name': full_name,
            'id_number': id_number,
            'phone_number': phone_number,
            'verification_code': code,
            'confirmation_token': '',
            'is_verified': False,
        }
    )

    send_mail_async('ChakulaMenu - Step 1: Your Verification Code', f'Hello {full_name},\n\nYour ChakulaMenu verification code is: {code}\n\nEnter this 6-digit code in the app to receive your final Gmail confirmation link.', email)

    return Response({'message': 'Step 1 complete: Verification code sent to your Gmail.', 'email': email}, status=status.HTTP_201_CREATED)

@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AuthBurstThrottle])
def verify_email(request):
    email = request.data.get('email', '').strip().lower()
    code = request.data.get('code', '').strip()
    frontend_url = request.data.get('frontend_url', 'http://localhost:5173').strip()

    user = User.objects.filter(email__iexact=email).first()
    if not user or not hasattr(user, 'seller_profile'):
        return Response({'error': 'Account not found.'}, status=status.HTTP_404_NOT_FOUND)

    profile = user.seller_profile
    if profile.verification_code != code:
        return Response({'error': 'Invalid verification code.'}, status=status.HTTP_400_BAD_REQUEST)

    token = uuid.uuid4().hex
    profile.verification_code = ''
    profile.confirmation_token = token
    profile.save()

    confirm_link = request.build_absolute_uri(f"/api/confirm-link/?token={token}&next={quote(frontend_url)}")

    send_mail_async('ChakulaMenu - Step 2: Click Your Confirmation Link', f'Hello {profile.full_name},\n\nYour code was verified! Click the confirmation link below to activate your ChakulaMenu seller account:\n\n{confirm_link}\n\nOnce clicked, you can sign in immediately.', email)

    return Response({
        'message': 'Code verified! A confirmation link has been sent to your Gmail. Open your email and click the link to activate your account.',
        'link_sent': True,
    })

@api_view(['GET'])
@permission_classes([AllowAny])
def confirm_link(request):
    token = request.GET.get('token', '').strip()
    next_url = _safe_frontend_url(request.GET.get('next', ''))

    profile = SellerProfile.objects.filter(confirmation_token=token).exclude(confirmation_token='').first()
    if not profile:
        return HttpResponse(
            "<h2>Invalid or Expired Confirmation Link</h2><p>Please request a new code in ChakulaMenu.</p>",
            status=400
        )

    user = profile.user
    profile.is_verified = True
    profile.confirmation_token = ''
    profile.save()

    redirect_target = f"{next_url}/?confirmed=1"
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta name="viewport" content="width=device-width, initial-scale=1.0">
      <title>ChakulaMenu - Account Confirmed</title>
      <meta http-equiv="refresh" content="2;url={redirect_target}">
    </head>
    <body style="font-family: system-ui, sans-serif; background: #f0fdf4; display: flex; align-items: center; justify-content: center; min-height: 100vh; margin: 0; padding: 16px;">
      <div style="background: white; padding: 28px; border-radius: 14px; max-width: 420px; text-align: center; box-shadow: 0 8px 24px rgba(0,0,0,0.1);">
        <h1 style="color: #14532d; margin-top: 0;">Account Confirmed!</h1>
        <p style="color: #374151;">Hello <strong>{profile.full_name}</strong>, your email is verified! Your seller account is now awaiting admin approval.</p>
        <p style="color: #6b7280; font-size: 0.9rem;">Redirecting you back to login...</p>
        <a href="{redirect_target}" style="display: inline-block; margin-top: 12px; background: #15803d; color: white; text-decoration: none; padding: 12px 20px; border-radius: 8px; font-weight: 700;">Open ChakulaMenu Login</a>
      </div>
    </body>
    </html>
    """
    return HttpResponse(html)

@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AuthBurstThrottle])
def custom_login(request):
    identifier = request.data.get('username', '').strip().lower()
    password = request.data.get('password', '')
    user = User.objects.filter(email__iexact=identifier).first() or User.objects.filter(username__iexact=identifier).first()

    if not user or not user.check_password(password):
        return Response({'error': 'Invalid email/username or password.'}, status=status.HTTP_400_BAD_REQUEST)
    if not user.is_active:
        profile = getattr(user, 'seller_profile', None)
        if profile and profile.is_verified:
            return Response({'error': 'Your email is verified. Please wait for admin approval before logging in.'}, status=status.HTTP_403_FORBIDDEN)
        if profile and profile.confirmation_token:
            return Response({'error': 'Please click the confirmation link sent to your Gmail before logging in.'}, status=status.HTTP_403_FORBIDDEN)
        return Response({'error': 'Please verify your email code first.', 'needs_verification': True, 'email': user.email}, status=status.HTTP_403_FORBIDDEN)

    token, _ = Token.objects.get_or_create(user=user)
    display_name = getattr(getattr(user, 'seller_profile', None), 'full_name', '') or user.first_name or user.username
    return Response({'token': token.key, 'display_name': display_name, 'is_staff': user.is_staff})

@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AuthBurstThrottle])
def forgot_password(request):
    email = request.data.get('email', '').strip().lower()
    user = User.objects.filter(email__iexact=email).first()
    if not user:
        return Response({'error': 'No account found with that email.'}, status=status.HTTP_404_NOT_FOUND)

    code = generate_code()
    profile, _ = SellerProfile.objects.get_or_create(
        user=user, defaults={'full_name': user.username, 'id_number': f'ADMIN-{user.id}', 'phone_number': ''}
    )
    profile.verification_code = code
    profile.save()

    send_mail_async('ChakulaMenu - Password Reset Code', f'Your ChakulaMenu password reset code is: {code}', email)

    return Response({'message': 'Password reset code sent to your email.'})

@api_view(['POST'])
@permission_classes([AllowAny])
@throttle_classes([AuthBurstThrottle])
def reset_password(request):
    email = request.data.get('email', '').strip().lower()
    code = request.data.get('code', '').strip()
    new_password = request.data.get('new_password', '')

    user = User.objects.filter(email__iexact=email).first()
    if not user or not hasattr(user, 'seller_profile') or user.seller_profile.verification_code != code:
        return Response({'error': 'Invalid email or reset code.'}, status=status.HTTP_400_BAD_REQUEST)

    user.set_password(new_password)
    user.save()
    user.seller_profile.verification_code = ''
    user.seller_profile.confirmation_token = ''
    user.seller_profile.save()
    return Response({'message': 'Password reset successful! Please log in.'})

from rest_framework.permissions import IsAdminUser

@api_view(['GET'])
@permission_classes([IsAdminUser])
def admin_sellers_list(request):
    profiles = SellerProfile.objects.select_related('user').filter(user__is_staff=False).order_by('-user__date_joined')
    data = [
        {
            'user_id': p.user.id,
            'full_name': p.full_name,
            'email': p.user.email,
            'id_number': p.id_number,
            'phone_number': p.phone_number,
            'is_verified': p.is_verified,
            'is_approved': p.user.is_active,
            'date_joined': p.user.date_joined,
        }
        for p in profiles
    ]
    return Response(data)

@api_view(['POST'])
@permission_classes([IsAdminUser])
def admin_toggle_seller(request, user_id):
    approve = bool(request.data.get('approve', True))
    seller = User.objects.filter(id=user_id, is_staff=False).first()
    if not seller:
        return Response({'error': 'Seller not found.'}, status=status.HTTP_404_NOT_FOUND)
    was_active = seller.is_active
    seller.is_active = approve
    seller.save(update_fields=['is_active'])
    if approve and not was_active and seller.email:
        full_name = getattr(getattr(seller, 'seller_profile', None), 'full_name', '') or seller.first_name or seller.username
        login_url = _safe_frontend_url('') if '_safe_frontend_url' in globals() else os.environ.get('FRONTEND_URL', 'http://localhost:5173')
        send_mail_async(
            'ChakulaMenu - Seller Account Approved!',
            f'Hello {full_name},\n\nYour ChakulaMenu seller account has been approved by the admin.\n\nYou can now log in and start recording meals at:\n{login_url}\n\nWelcome to ChakulaMenu!',
            seller.email
        )
    return Response({'message': 'Seller updated.', 'is_approved': approve})
