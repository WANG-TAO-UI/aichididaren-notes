# -*- coding: utf-8 -*-
"""账号相关视图：注册、登录、登出。复用 Django 内置 auth 用户体系。"""

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth import get_user_model
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

User = get_user_model()


def register(request):
    """注册：校验用户名/两次密码后自动登录。"""
    if request.user.is_authenticated:
        return redirect("notes:home")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        password2 = request.POST.get("password2", "")

        context = {"username": username, "email": email}
        if not (2 <= len(username) <= 20):
            context["error"] = "用户名长度须在 2～20 个字符之间"
        elif User.objects.filter(username=username).exists():
            context["error"] = "该用户名已被注册"
        elif email and ("@" not in email or "." not in email):
            context["error"] = "请输入有效的邮箱地址"
        elif len(password) < 6:
            context["error"] = "密码长度不能少于 6 位"
        elif password != password2:
            context["error"] = "两次输入的密码不一致"
        else:
            user = User.objects.create_user(username=username, email=email, password=password)
            login(request, user)
            messages.success(request, f"欢迎加入，{username}！先写下第一篇笔记吧。")
            return redirect("notes:home")
        return render(request, "accounts/register.html", context)

    return render(request, "accounts/register.html")


def login_view(request):
    """登录：支持 ?next= 登录后跳回原页面。"""
    if request.user.is_authenticated:
        return redirect("notes:home")

    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f"欢迎回来，{user.username}")
            return redirect(request.GET.get("next") or "notes:home")
        return render(request, "accounts/login.html", {
            "username": username,
            "error": "用户名或密码错误",
        })

    return render(request, "accounts/login.html")


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "已退出登录")
    return redirect("notes:home")
