# -*- coding: utf-8 -*-
"""notes 应用网页端视图（模板渲染），API 视图集中在 api.py。"""

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from PIL import Image, UnidentifiedImageError

from .models import Comment, Favorite, Like, Note, Tag
from .sanitizer import html_to_text, sanitize_html

User = get_user_model()

MAX_TAGS = 5
MAX_IMAGE_SIZE = 5 * 1024 * 1024


# ---------------------------------------------------------------------------
# 通用小工具
# ---------------------------------------------------------------------------
def parse_tag_names(raw):
    """把「Python, 数据库，算法」拆成去重后的标签名列表。"""
    for sep in ("，", "、", "#", ";", "；", "\n"):
        raw = raw.replace(sep, ",")
    names = [n.strip()[:30] for n in raw.split(",") if n.strip()]
    unique = []
    for name in names:
        if name not in unique:
            unique.append(name)
    return unique[:MAX_TAGS]


def validate_image(upload):
    """校验上传文件确实是图片且不超过 5MB，返回错误信息或 None。"""
    if upload.size > MAX_IMAGE_SIZE:
        return "图片不能超过 5MB"
    try:
        img = Image.open(upload)
        img.verify()
    except (UnidentifiedImageError, OSError):
        return "上传的文件不是有效的图片"
    return None


def can_manage(user, note):
    return user.is_authenticated and (user.is_staff or note.author_id == user.id)


def staff_required(view):
    """管理员视图装饰器：普通用户访问返回 403，而不是静默跳转。"""
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied("只有管理员可以进入管理后台")
        return view(request, *args, **kwargs)

    wrapper.__name__ = view.__name__
    wrapper.__doc__ = view.__doc__
    return wrapper


# ---------------------------------------------------------------------------
# 笔记广场
# ---------------------------------------------------------------------------
def home(request):
    """首页：搜索 + 标签筛选 + 最新/最热排序 + 分页。"""
    q = request.GET.get("q", "").strip()
    tag_id = request.GET.get("tag", "").strip()
    sort = request.GET.get("sort", "latest")

    note_list = Note.objects.select_related("author").prefetch_related("tags")
    active_tag = None

    if tag_id.isdigit():
        active_tag = Tag.objects.filter(pk=int(tag_id)).first()
        if active_tag:
            note_list = note_list.filter(tags=active_tag)
    if q:
        note_list = note_list.filter(Q(title__icontains=q) | Q(content__icontains=q))

    if sort == "hot":
        note_list = note_list.annotate(hot=Count("likes")).order_by("-hot", "-views", "-created")
    elif sort == "favorite":
        note_list = note_list.annotate(hot=Count("favorites")).order_by("-hot", "-created")
    else:
        sort = "latest"
        note_list = note_list.order_by("-created")

    paginator = Paginator(note_list, 9)
    page_obj = paginator.get_page(request.GET.get("page"))

    spotlight = (
        Note.objects.select_related("author")
        .prefetch_related("tags")
        .order_by("-views", "-created")
        .first()
    )

    return render(request, "notes/home.html", {
        "page_obj": page_obj,
        "paginator": paginator,
        "q": q,
        "sort": sort,
        "active_tag": active_tag,
        "spotlight": spotlight,
        "tag_list": Tag.objects.annotate(cnt=Count("notes")).order_by("-cnt", "name")[:14],
        "note_total": paginator.count,
        "page_title": "笔记广场",
    })


def note_detail(request, pk):
    """笔记详情：浏览量 +1，展示正文、标签、评论区与相关推荐。"""
    note = get_object_or_404(
        Note.objects.select_related("author").prefetch_related("tags", "comments__author"), pk=pk
    )
    Note.objects.filter(pk=pk).update(views=note.views + 1)
    note.views = note.views + 1

    related = (
        Note.objects.filter(tags__in=note.tags.all())
        .exclude(pk=note.pk)
        .select_related("author")
        .distinct()
        .order_by("-created")[:3]
    )

    return render(request, "notes/detail.html", {
        "note": note,
        "comments": note.comments.select_related("author"),
        "related_notes": related,
        "liked": note.is_liked_by(request.user),
        "favorited": note.is_favorited_by(request.user),
        "can_manage": can_manage(request.user, note),
        "page_title": note.title,
    })


# ---------------------------------------------------------------------------
# 笔记发布 / 编辑 / 删除
# ---------------------------------------------------------------------------
def _form_context(request, note=None):
    """编辑器页面需要的上下文：已有标签、表单回填数据。"""
    selected = ",".join(note.tag_names()) if note else ""
    return {
        "note": note,
        "all_tags": Tag.objects.annotate(cnt=Count("notes")).order_by("-cnt", "name")[:40],
        "selected_tags": selected,
        "page_title": "编辑笔记" if note else "写笔记",
    }


def _save_note_from_request(request, note=None):
    """从 POST 读取并校验笔记字段，成功返回 (note, None)，失败返回 (None, 错误)。"""
    title = request.POST.get("title", "").strip()
    raw_content = request.POST.get("content", "")
    safe_content = sanitize_html(raw_content)
    plain = html_to_text(safe_content)
    tag_names = parse_tag_names(request.POST.get("tags", ""))
    cover = request.FILES.get("cover")

    if not (3 <= len(title) <= 120):
        return None, "标题长度须在 3～120 个字符之间"
    if len(plain) < 10:
        return None, "正文至少需要 10 个字，先写点内容吧"
    if cover:
        error = validate_image(cover)
        if error:
            return None, error

    obj = note or Note(author=request.user)
    obj.title = title
    obj.content = safe_content

    if cover:
        obj.cover = cover
    elif request.POST.get("remove_cover") == "1":
        obj.cover = None

    obj.save()
    tags = []
    for name in tag_names:
        tag, _ = Tag.objects.get_or_create(name=name)
        tags.append(tag)
    obj.tags.set(tags)
    return obj, None


@login_required
def note_create(request):
    if request.method == "POST":
        obj, error = _save_note_from_request(request)
        if error:
            context = _form_context(request)
            context.update({
                "error": error,
                "form_title": request.POST.get("title", ""),
                "form_content": sanitize_html(request.POST.get("content", "")),
                "form_tags": request.POST.get("tags", ""),
            })
            return render(request, "notes/form.html", context)
        messages.success(request, "笔记已发布，去看看吧。")
        return redirect("notes:note_detail", pk=obj.pk)

    return render(request, "notes/form.html", _form_context(request))


@login_required
def note_edit(request, pk):
    note = get_object_or_404(Note, pk=pk)
    if not can_manage(request.user, note):
        raise PermissionDenied("只能编辑自己的笔记")

    if request.method == "POST":
        obj, error = _save_note_from_request(request, note=note)
        if error:
            context = _form_context(request, note)
            context.update({
                "error": error,
                "form_title": request.POST.get("title", ""),
                "form_content": sanitize_html(request.POST.get("content", "")),
                "form_tags": request.POST.get("tags", ""),
            })
            return render(request, "notes/form.html", context)
        messages.success(request, "修改已保存。")
        return redirect("notes:note_detail", pk=obj.pk)

    context = _form_context(request, note)
    context.update({
        "form_title": note.title,
        "form_content": note.content,
        "form_tags": ",".join(note.tag_names()),
    })
    return render(request, "notes/form.html", context)


@login_required
@require_POST
def note_delete(request, pk):
    note = get_object_or_404(Note, pk=pk)
    if not can_manage(request.user, note):
        raise PermissionDenied("只能删除自己的笔记")
    title = note.title
    note.delete()
    messages.success(request, f"《{title}》已删除。")
    return redirect(request.POST.get("next") or "notes:my_notes")


@login_required
@require_POST
def comment_create(request, pk):
    note = get_object_or_404(Note, pk=pk)
    content = request.POST.get("content", "").strip()
    if not content:
        messages.error(request, "评论内容不能为空")
    elif len(content) > 500:
        messages.error(request, "评论不能超过 500 字")
    else:
        Comment.objects.create(note=note, author=request.user, content=content)
        messages.success(request, "评论已发布")
    return redirect(reverse("notes:note_detail", args=[pk]) + "#comments")


# ---------------------------------------------------------------------------
# 个人中心
# ---------------------------------------------------------------------------
@login_required
def my_notes(request):
    notes = (
        Note.objects.filter(author=request.user)
        .prefetch_related("tags")
        .annotate(likes_cnt=Count("likes"), favs_cnt=Count("favorites"))
        .order_by("-created")
    )
    return render(request, "notes/my_notes.html", {
        "notes": notes,
        "page_title": "我的笔记",
    })


@login_required
def favorites(request):
    fav_list = (
        Favorite.objects.filter(user=request.user)
        .select_related("note", "note__author")
        .prefetch_related("note__tags")
    )
    return render(request, "notes/favorites.html", {
        "favorites": fav_list,
        "page_title": "我的收藏",
    })


@login_required
def profile(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        if email and ("@" not in email or "." not in email):
            messages.error(request, "请输入有效的邮箱地址")
        else:
            request.user.email = email
            request.user.save(update_fields=["email"])
            messages.success(request, "资料已更新")
        return redirect("notes:profile")

    notes = Note.objects.filter(author=request.user)
    return render(request, "notes/profile.html", {
        "profile_user": request.user,
        "my_note_count": notes.count(),
        "received_likes": Like.objects.filter(note__author=request.user).count(),
        "received_favorites": Favorite.objects.filter(note__author=request.user).count(),
        "my_tags": Tag.objects.filter(notes__author=request.user).annotate(cnt=Count("notes")).order_by("-cnt")[:10],
        "recent_notes": notes.order_by("-created")[:4],
        "page_title": "个人中心",
    })


def tag_index(request):
    tags = Tag.objects.annotate(cnt=Count("notes")).order_by("-cnt", "name")
    return render(request, "notes/tags.html", {"tags": tags, "page_title": "标签广场"})


# ---------------------------------------------------------------------------
# 管理后台（自定义页面，体现“普通用户 / 管理员”两级权限）
# ---------------------------------------------------------------------------
@staff_required
def dashboard(request):
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "add_tag":
            name = request.POST.get("name", "").strip()[:30]
            desc = request.POST.get("description", "").strip()[:120]
            if not name:
                messages.error(request, "标签名不能为空")
            elif Tag.objects.filter(name=name).exists():
                messages.error(request, f"标签「{name}」已存在")
            else:
                Tag.objects.create(name=name, description=desc)
                messages.success(request, f"已新增标签「{name}」")
        elif action == "delete_tag":
            tag = Tag.objects.filter(pk=request.POST.get("tag_id")).first()
            if tag:
                name = tag.name
                tag.delete()
                messages.success(request, f"已删除标签「{name}」")
        elif action == "delete_note":
            note = Note.objects.filter(pk=request.POST.get("note_id")).first()
            if note:
                title = note.title
                note.delete()
                messages.success(request, f"已删除笔记《{title}》")
        elif action == "toggle_user":
            target = User.objects.filter(pk=request.POST.get("user_id")).first()
            if target and target.pk != request.user.pk:
                target.is_active = not target.is_active
                target.save(update_fields=["is_active"])
                messages.success(request, f"用户 {target.username} 已{'启用' if target.is_active else '禁用'}")
        return redirect("notes:dashboard")

    users = User.objects.annotate(note_cnt=Count("notes")).order_by("-date_joined")[:20]
    tags = Tag.objects.annotate(cnt=Count("notes")).order_by("-cnt", "name")
    recent_notes = Note.objects.select_related("author").order_by("-created")[:10]
    stats = {
        "users": User.objects.count(),
        "notes": Note.objects.count(),
        "comments": Comment.objects.count(),
        "tags": Tag.objects.count(),
        "likes": Like.objects.count(),
        "favorites": Favorite.objects.count(),
        "views": sum(Note.objects.values_list("views", flat=True)),
    }
    return render(request, "notes/dashboard.html", {
        "stats": stats,
        "users": users,
        "tags": tags,
        "recent_notes": recent_notes,
        "page_title": "管理后台",
    })


def api_docs(request):
    """REST API 说明页，同时作为第 9 章接口成果的演示入口。"""
    return render(request, "notes/api_docs.html", {
        "page_title": "开放接口",
        "note_count": Note.objects.count(),
        "tag_count": Tag.objects.count(),
    })
