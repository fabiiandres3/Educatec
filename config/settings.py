from pathlib import Path
import os
from urllib.parse import urlparse

import dj_database_url
from django.core.exceptions import ImproperlyConfigured


# =========================================================
# RUTAS
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent


def load_local_env(env_path):
    """Carga pares KEY=VALUE desde .env sin requerir dependencias externas."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)


load_local_env(BASE_DIR / ".env")


# =========================================================
# SEGURIDAD
# =========================================================

SECRET_KEY = os.environ.get("SECRET_KEY", "django-insecure-local-development-only")
DEBUG = os.environ.get("DEBUG", "true").lower() in {"1", "true", "yes"}
ALLOWED_HOSTS = [host.strip() for host in os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if host.strip()]

# Dominios públicos de la aplicación. Se combinan con ALLOWED_HOSTS del
# entorno para conservar cualquier host adicional ya configurado en Render.
for host in ("educatec.online", "www.educatec.online"):
    if host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(host)

RENDER_EXTERNAL_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
if RENDER_EXTERNAL_HOSTNAME and RENDER_EXTERNAL_HOSTNAME not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

CSRF_TRUSTED_ORIGINS = [origin.strip() for origin in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",") if origin.strip()]
for origin in ("https://educatec.online", "https://www.educatec.online"):
    if origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(origin)
if RENDER_EXTERNAL_HOSTNAME:
    render_origin = f"https://{RENDER_EXTERNAL_HOSTNAME}"
    if render_origin not in CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS.append(render_origin)

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = bool(RENDER_EXTERNAL_HOSTNAME) and not DEBUG
SESSION_COOKIE_SECURE = bool(RENDER_EXTERNAL_HOSTNAME) and not DEBUG
CSRF_COOKIE_SECURE = bool(RENDER_EXTERNAL_HOSTNAME) and not DEBUG
# Enable HSTS only on Render's HTTPS hostname; keep it scoped to this host.
SECURE_HSTS_SECONDS = (
    int(os.environ.get("SECURE_HSTS_SECONDS", "31536000"))
    if RENDER_EXTERNAL_HOSTNAME and not DEBUG
    else 0
)
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False


# =========================================================
# APLICACIONES
# =========================================================

INSTALLED_APPS = [

    # Place the user app before django.contrib.auth so its createsuperuser
    # management command takes precedence over Django's built-in command.
    'apps.user',

    # -----------------------------------------------------
    # Django
    # -----------------------------------------------------

    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # -----------------------------------------------------
    # Django Sites
    # -----------------------------------------------------

    'django.contrib.sites',

    # -----------------------------------------------------
    # Extensiones
    # -----------------------------------------------------

    'django_extensions',
    'embed_video',

    # -----------------------------------------------------
    # Django Allauth
    # -----------------------------------------------------

    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
    'allauth.socialaccount.providers.microsoft',

    # -----------------------------------------------------
    # Aplicaciones del proyecto
    # -----------------------------------------------------

    'apps.alumnos',
    'apps.soporte',
    'apps.paneles',
    'apps.clases',
    'apps.cursos',
    'apps.tareas',
    'apps.docentes',
    'apps.asistencia',
    "apps.eventos",
    'apps.horario',
    "apps.calificaciones",
    "apps.boletin",
    
]
# =========================================================
# DJANGO SITES
# =========================================================

SITE_ID = int(os.environ.get("SITE_ID", "2"))

ACCOUNT_ADAPTER = "apps.user.adapters.CustomAccountAdapter"


# =========================================================
# DJANGO ALLAUTH
# =========================================================


# Permitir iniciar sesión directamente con Google
# sin mostrar una página intermedia.

SOCIALACCOUNT_LOGIN_ON_GET = True
SOCIALACCOUNT_AUTO_SIGNUP = False
SOCIALACCOUNT_FORMS = {
    "signup": "apps.user.adapters.GoogleSignupForm",
}
ACCOUNT_FORMS = {
    "signup": "apps.user.adapters.AccountSignupForm",
}


# Permitir identificar usuarios mediante
# el correo electrónico de Google.

SOCIALACCOUNT_EMAIL_AUTHENTICATION = True


# Conectar automáticamente una cuenta de Google
# con un usuario existente que tenga el mismo correo.

SOCIALACCOUNT_EMAIL_AUTHENTICATION_AUTO_CONNECT = True


# =========================================================
# ADAPTADOR PERSONALIZADO DE GOOGLE
# =========================================================

SOCIALACCOUNT_ADAPTER = (
    "apps.user.adapters.CustomSocialAccountAdapter"
)


# =========================================================
# REDIRECCIONES
# =========================================================

# Después de iniciar sesión correctamente.

LOGIN_REDIRECT_URL = "/redireccionar/"


# Después de cerrar sesión.

LOGOUT_REDIRECT_URL = "/"


# URL utilizada cuando una vista requiere
# que el usuario esté autenticado.

LOGIN_URL = "/login/"


# =========================================================
# CONFIGURACIÓN DE GOOGLE
# =========================================================

SOCIALACCOUNT_PROVIDERS = {

    "google": {

        "SCOPE": [

            "profile",

            "email",

        ],

        "AUTH_PARAMS": {

            "access_type": "online",

        },

    },

    "microsoft": {
        "SCOPE": ["User.Read"],
        "AUTH_PARAMS": {"prompt": "select_account"},
    },

}

# Credenciales opcionales por entorno. Si no están definidas, allauth toma la
# aplicación Google guardada en Social applications de la base compartida.
GOOGLE_CLIENT_ID = os.environ.get("GOOGLE_CLIENT_ID", "").strip()
GOOGLE_CLIENT_SECRET = os.environ.get("GOOGLE_CLIENT_SECRET", "").strip()
if GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET:
    SOCIALACCOUNT_PROVIDERS["google"]["APP"] = {
        "client_id": GOOGLE_CLIENT_ID,
        "secret": GOOGLE_CLIENT_SECRET,
        "key": "",
        # Prefiere la configuración de Django Admin cuando ya existe en la BD;
        # usa estas credenciales como alternativa si no hay una SocialApp.
        "settings": {"hidden": True},
    }


# =========================================================
# MIDDLEWARE
# =========================================================

MIDDLEWARE = [

    'django.middleware.security.SecurityMiddleware',
    *(
        ['whitenoise.middleware.WhiteNoiseMiddleware']
        if not DEBUG else []
    ),

    'django.contrib.sessions.middleware.SessionMiddleware',

    'django.middleware.common.CommonMiddleware',

    'django.middleware.csrf.CsrfViewMiddleware',

    'django.contrib.auth.middleware.AuthenticationMiddleware',

    'django.contrib.messages.middleware.MessageMiddleware',

    'django.middleware.clickjacking.XFrameOptionsMiddleware',

    # -----------------------------------------------------
    # Django Allauth
    # -----------------------------------------------------

    'allauth.account.middleware.AccountMiddleware',

]


# =========================================================
# URLS
# =========================================================

ROOT_URLCONF = 'config.urls'


# =========================================================
# TEMPLATES
# =========================================================

TEMPLATES = [

    {

        'BACKEND':
            'django.template.backends.django.DjangoTemplates',

        'DIRS': [

            BASE_DIR / 'templates'

        ],

        'APP_DIRS': True,

        'OPTIONS': {

            'context_processors': [

                'django.template.context_processors.request',

                'django.contrib.auth.context_processors.auth',

                'django.contrib.messages.context_processors.messages',
                'apps.user.context_processors.notificaciones_no_leidas',

            ],

        },

    },

]


# =========================================================
# WSGI
# =========================================================

WSGI_APPLICATION = 'config.wsgi.application'


# =========================================================
# BASE DE DATOS
# =========================================================

DATABASE_URL = os.environ.get("DATABASE_URL")
IS_RENDER = os.environ.get("RENDER", "").lower() == "true"
if IS_RENDER and not DATABASE_URL:
    raise ImproperlyConfigured(
        "Define DATABASE_URL in Render and point it to the PostgreSQL database."
    )
if IS_RENDER and not DATABASE_URL.startswith(("postgres://", "postgresql://")):
    raise ImproperlyConfigured(
        "DATABASE_URL in Render must point to PostgreSQL, not SQLite."
    )

if DATABASE_URL:
    database_host = urlparse(DATABASE_URL).hostname or ""
    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=600,
            conn_health_checks=True,
            ssl_require=database_host not in {"localhost", "127.0.0.1"},
        ),
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        },
    }

# =========================================================

# Django utilizará el servidor SMTP de Gmail
# para enviar correos reales.

EMAIL_BACKEND = (
    "django.core.mail.backends.smtp.EmailBackend"
)


# Servidor SMTP de Gmail.

EMAIL_HOST = "smtp.gmail.com"


# Puerto SMTP para conexión TLS.

EMAIL_PORT = 587


# Activar conexión segura TLS.

EMAIL_USE_TLS = True


# Cuenta Gmail que utilizará Educatec
# para enviar los correos.

EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL") or EMAIL_HOST_USER


# =========================================================
# VALIDACIÓN DE CONTRASEÑAS
# =========================================================

AUTH_PASSWORD_VALIDATORS = [

    {

        'NAME':
            'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',

    },

    {

        'NAME':
            'django.contrib.auth.password_validation.MinimumLengthValidator',

    },

    {

        'NAME':
            'django.contrib.auth.password_validation.CommonPasswordValidator',

    },

    {

        'NAME':
            'django.contrib.auth.password_validation.NumericPasswordValidator',

    },

]


# =========================================================
# INTERNACIONALIZACIÓN
# =========================================================

LANGUAGE_CODE = 'es'


TIME_ZONE = 'America/Bogota'


USE_I18N = True


USE_TZ = True


# =========================================================
# ARCHIVOS ESTÁTICOS
# =========================================================

STATIC_URL = "/static/"

STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
from apps.eventos.storage import build_event_image_storage_config

STORAGES = {
    "default": {
        "BACKEND": "apps.eventos.storage.EventoImageStorageRouter",
    },
    "local_media": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "event_images": build_event_image_storage_config(os.environ),
    "staticfiles": {
        "BACKEND": (
            "whitenoise.storage.CompressedManifestStaticFilesStorage"
            if not DEBUG
            else "django.contrib.staticfiles.storage.StaticFilesStorage"
        ),
    },
}


# =========================================================
# ARCHIVOS MEDIA
# =========================================================

MEDIA_URL = '/media/'


MEDIA_ROOT = BASE_DIR / 'media'


# =========================================================
# USUARIO PERSONALIZADO
# =========================================================

AUTH_USER_MODEL = 'user.Usuario'
