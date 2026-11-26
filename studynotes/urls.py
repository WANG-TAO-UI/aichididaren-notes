"""学习笔记分享平台 —— 项目总路由。

分层：
  /              网页端（模板渲染）
  /accounts/     注册 / 登录 / 登出
  /api/v1/       RESTful 接口
  /admin/        Django 原生后台（管理员维护数据）
  /media/        用户上传的封面与编辑器插图（DEBUG 时由 Django 托管）
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("notes.accounts_urls")),
    path("api/v1/", include("notes.api_urls")),
    path("", include("notes.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
