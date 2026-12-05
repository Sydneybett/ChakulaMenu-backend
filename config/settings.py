import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.environ.get('SECRET_KEY', 'local-dev-only-key-change-on-render')
DEBUG = os.environ.get('DEBUG', 'True') == 'True'
ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework.authtoken',
    'corsheaders',
    'meals',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '30/minute',
        'user': '300/minute',
    },
}

CORS_ALLOW_ALL_ORIGINS = os.environ.get('DEBUG', 'True') == 'True'
CORS_ALLOWED_ORIGINS = ['capacitor://localhost', 'http://localhost', 'https://localhost']
ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Africa/Nairobi'
USE_I18N = True
USE_TZ = True
STATIC_URL = 'static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'




EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.' + 'gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = f"ChakulaMenu <{EMAIL_HOST_USER}>"
EMAIL_TIMEOUT = 15

# --- CHAKULAMENU SECURITY HARDENING ---
import os as _os
from pathlib import Path as _Path
_env_file = _Path(__file__).resolve().parent.parent / ".env"
if _env_file.exists():
    for _line in _env_file.read_text().splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            _k, _v = _line.split("=", 1)
            _os.environ.setdefault(_k.strip(), _v.strip().strip('"').strip("'"))

if "DJANGO_DEBUG" in _os.environ:
    DEBUG = _os.environ["DJANGO_DEBUG"].lower() == "true"

if "DJANGO_SECRET_KEY" in _os.environ:
    SECRET_KEY = _os.environ["DJANGO_SECRET_KEY"]

if "DJANGO_ALLOWED_HOSTS" in _os.environ:
    ALLOWED_HOSTS = [h.strip() for h in _os.environ["DJANGO_ALLOWED_HOSTS"].split(",") if h.strip()]

REST_FRAMEWORK = globals().get("REST_FRAMEWORK", {})
REST_FRAMEWORK["DEFAULT_THROTTLE_CLASSES"] = [
    "rest_framework.throttling.AnonRateThrottle",
    "rest_framework.throttling.UserRateThrottle",
]
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {
    "anon": "60/min",
    "user": "300/min",
    "auth_burst": "6/min",
}

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
CORS_ALLOW_ALL_ORIGINS = DEBUG
_frontend_origin = _os.environ.get("FRONTEND_URL", "").strip().rstrip("/")
CORS_ALLOWED_ORIGINS = list(dict.fromkeys([
    o for o in [
        "capacitor://localhost",
        "http://localhost",
        "https://localhost",
        "http://localhost:5173",
        _frontend_origin,
    ] if o
]))

if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

STATIC_ROOT = BASE_DIR / "staticfiles"

# --- RENDER & NEON PRODUCTION DATABASE + STATIC FILES ---
import dj_database_url as _dj_db
if _os.environ.get("DATABASE_URL"):
    DATABASES["default"] = _dj_db.config(conn_max_age=600, ssl_require=True)
STATIC_ROOT = BASE_DIR / "staticfiles"

# --- RENDER HOSTNAME & CSRF TRUST ---
_render_host = _os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
if _render_host and _render_host not in ALLOWED_HOSTS:
    ALLOWED_HOSTS = list(ALLOWED_HOSTS) + [_render_host, ".onrender.com"]
elif _os.environ.get("RENDER") and ".onrender.com" not in ALLOWED_HOSTS:
    ALLOWED_HOSTS = list(ALLOWED_HOSTS) + [".onrender.com"]

CSRF_TRUSTED_ORIGINS = [
    o for o in [
        f"https://{_render_host}" if _render_host else "",
        _os.environ.get("FRONTEND_URL", "").strip().rstrip("/"),
    ] if o.startswith("https://")
]
