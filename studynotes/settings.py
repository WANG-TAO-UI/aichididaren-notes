# -*- coding: utf-8 -*-
"""
学习笔记分享平台 —— Django 全局配置
课程技术栈：Python 3 + Django 6.x + SQLite；前端为 Django 模板 + 原生 JS。
"""

import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# 安全配置：SECRET_KEY 不写死在代码里
# 优先读取环境变量 DJANGO_SECRET_KEY；没有则读取项目根目录的 .secret_key；
# 首次运行自动生成并保存。提交源码时 .secret_key 不应进入压缩包。
# ---------------------------------------------------------------------------
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
if not SECRET_KEY:
    _key_file = BASE_DIR / ".secret_key"
    if _key_file.exists():
        SECRET_KEY = _key_file.read_text(encoding="utf-8").strip()
    else:
        SECRET_KEY = secrets.token_urlsafe(50)
        _key_file.write_text(SECRET_KEY, encoding="utf-8")

# 演示环境开启 DEBUG；生产部署时用环境变量关闭
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"

# 课程要求局域网内可访问，因此允许本机与局域网地址
ALLOWED_HOSTS = ["*"]

# Django 4.0+ 通过公网IP/域名访问时必须配置，否则POST请求被CSRF中间件拒绝
CSRF_TRUSTED_ORIGINS = [
    "http://8.137.166.186:8080",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "https://app.aichididaren.dpdns.org",
    "http://app.aichididaren.dpdns.org",
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "notes",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "studynotes.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "notes.context_processors.site_stats",
            ],
        },
    },
]

WSGI_APPLICATION = "studynotes.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 6}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "zh-hans"
TIME_ZONE = "Asia/Shanghai"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# 登录相关路由
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "notes:home"
LOGOUT_REDIRECT_URL = "notes:home"

# 上传限制：编辑器插图与封面图都不超过 5MB
DATA_UPLOAD_MAX_MEMORY_SIZE = 8 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 8 * 1024 * 1024

MESSAGE_STORAGE = "django.contrib.messages.storage.session.SessionStorage"

# Sub-path deployment cookie settings
# SESSION_COOKIE_PATH removed
# CSRF_COOKIE_PATH removed
# FORCE_SCRIPT_NAME removed
