# -*- coding: utf-8 -*-
"""
RESTful API（第 9 章）

约定：
1. URI 只用名词复数：/api/v1/notes/、/api/v1/notes/<id>/comments/
2. HTTP 方法表达动作：GET 查、POST 增、PUT/PATCH 改、DELETE 删
3. HTTP 状态码表达结果：200/201/204/400/401/403/404/405
4. 请求与响应统一 JSON；GET 公开，写接口需登录，删改笔记需作者或管理员

接口调用方是程序，不携带浏览器会话的 CSRF Cookie，故统一 csrf_exempt。
生产环境应改为 Token / JWT 鉴权，课程文档第 9 章对此有讨论。
"""

import json
import os
import uuid

from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from PIL import Image, UnidentifiedImageError

from .models import Comment, Favorite, Like, Note, Tag
from .sanitizer import html_to_text, sanitize_html
from .views import MAX_IMAGE_SIZE, parse_tag_names, validate_image

User = get_user_model()


# ---------------------------------------------------------------------------
# 通用工具
# ---------------------------------------------------------------------------
def error(message, status=400):
    return JsonResponse({"error": message}, status=status)


def get_json(request):
    try:
        return json.loads(request.body.decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None


def api_login_required(view):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return error("请先登录后再调用此接口", status=401)
        return view(request, *args, **kwargs)

    wrapper.__name__ = view.__name__
    return wrapper


def note_dict(note, request, detail=False):
    data = {
        "id": note.id,
        "title": note.title,
        "summary": note.summary(),
        "cover": request.build_absolute_uri(note.cover.url) if note.cover else None,
        "author": {"id": note.author_id, "username": note.author.username},
        "tags": [{"id": t.id, "name": t.name} for t in note.tags.all()],
        "views": note.views,
        "likeCount": note.likes.count(),
        "favoriteCount": note.favorites.count(),
        "commentCount": note.comments.count(),
        "liked": note.is_liked_by(request.user),
        "favorited": note.is_favorited_by(request.user),
        "createdAt": note.created.strftime("%Y-%m-%d %H:%M"),
        "updatedAt": note.updated.strftime("%Y-%m-%d %H:%M"),
    }
    if detail:
        data["content"] = note.content
    return data


def comment_dict(comment):
    return {
        "id": comment.id,
        "noteId": comment.note_id,
        "author": {"id": comment.author_id, "username": comment.author.username},
        "content": comment.content,
        "createdAt": comment.created.strftime("%Y-%m-%d %H:%M"),
    }


def can_manage(user, note):
    return user.is_authenticated and (user.is_staff or note.author_id == user.id)


# ---------------------------------------------------------------------------
# 笔记资源：/api/v1/notes/
# ---------------------------------------------------------------------------
@csrf_exempt
@require_http_methods(["GET", "POST"])
def notes_collection(request):
    if request.method == "GET":
        q = request.GET.get("q", "").strip()
        tag = request.GET.get("tag", "").strip()
        sort = request.GET.get("sort", "latest")

        queryset = Note.objects.select_related("author").prefetch_related("tags")
        if q:
            queryset = queryset.filter(Q(title__icontains=q) | Q(content__icontains=q))
        if tag:
            if tag.isdigit():
                queryset = queryset.filter(tags__id=int(tag))
            else:
                queryset = queryset.filter(tags__name=tag)

        if sort == "hot":
            queryset = queryset.annotate(hot=Count("likes")).order_by("-hot", "-views", "-created")
        else:
            queryset = queryset.order_by("-created")

        try:
            page_size = min(max(int(request.GET.get("page_size", 8)), 1), 20)
            page_no = int(request.GET.get("page", 1))
        except ValueError:
            return error("page / page_size 必须是整数")

        paginator = Paginator(queryset, page_size)
        if page_no < 1 or page_no > paginator.num_pages:
            return error(f"page 超出范围，当前共 {paginator.num_pages} 页")

        page = paginator.page(page_no)
        return JsonResponse({
            "count": paginator.count,
            "totalPages": paginator.num_pages,
            "page": page_no,
            "results": [note_dict(n, request) for n in page.object_list],
        })

    # ---- POST：发布笔记（需登录） ----
    if not request.user.is_authenticated:
        return error("请先登录后再发布笔记", status=401)

    body = get_json(request)
    if body is None:
        return error("请求正文不是合法的 JSON")

    title = (body.get("title") or "").strip()
    content = sanitize_html(body.get("content") or "")
    plain = html_to_text(content)
    tag_names = body.get("tags") or []
    if isinstance(tag_names, str):
        tag_names = parse_tag_names(tag_names)
    tag_names = [str(t).strip()[:30] for t in tag_names if str(t).strip()][:5]

    if not (3 <= len(title) <= 120):
        return error("title 长度须在 3～120 个字符之间")
    if len(plain) < 10:
        return error("content 至少需要 10 个字")

    note = Note.objects.create(title=title, content=content, author=request.user)
    note.tags.set([Tag.objects.get_or_create(name=name)[0] for name in tag_names])
    return JsonResponse(note_dict(note, request, detail=True), status=201)


@csrf_exempt
@require_http_methods(["GET", "PUT", "PATCH", "DELETE"])
def note_item(request, pk):
    try:
        note = Note.objects.get(pk=pk)
    except Note.DoesNotExist:
        return error(f"编号为 {pk} 的笔记不存在", status=404)

    if request.method == "GET":
        return JsonResponse(note_dict(note, request, detail=True))

    if not can_manage(request.user, note):
        return error("只有作者或管理员可以修改、删除这篇笔记", status=403)

    if request.method == "DELETE":
        note.delete()
        return JsonResponse({}, status=204)

    body = get_json(request)
    if body is None:
        return error("请求正文不是合法的 JSON")

    if "title" in body:
        title = (body["title"] or "").strip()
        if not (3 <= len(title) <= 120):
            return error("title 长度须在 3～120 个字符之间")
        note.title = title
    if "content" in body:
        content = sanitize_html(body["content"] or "")
        if len(html_to_text(content)) < 10:
            return error("content 至少需要 10 个字")
        note.content = content
    if "tags" in body:
        tag_names = body["tags"]
        if isinstance(tag_names, str):
            tag_names = parse_tag_names(tag_names)
        if not isinstance(tag_names, list):
            return error("tags 必须是数组或逗号分隔的字符串")
        note.tags.set([Tag.objects.get_or_create(name=str(t).strip()[:30])[0] for t in tag_names if str(t).strip()][:5])
    note.save()
    return JsonResponse(note_dict(note, request, detail=True))


# ---------------------------------------------------------------------------
# 点赞 / 收藏（切换式接口，供网页 AJAX 与外部调用复用）
# ---------------------------------------------------------------------------
@csrf_exempt
@api_login_required
@require_http_methods(["POST"])
def note_like_toggle(request, pk):
    note = Note.objects.filter(pk=pk).first()
    if not note:
        return error(f"编号为 {pk} 的笔记不存在", status=404)

    like = Like.objects.filter(note=note, user=request.user).first()
    if like:
        like.delete()
        liked = False
    else:
        Like.objects.create(note=note, user=request.user)
        liked = True
    return JsonResponse({"id": note.id, "liked": liked, "likeCount": note.likes.count()})


@csrf_exempt
@api_login_required
@require_http_methods(["POST"])
def note_favorite_toggle(request, pk):
    note = Note.objects.filter(pk=pk).first()
    if not note:
        return error(f"编号为 {pk} 的笔记不存在", status=404)

    fav = Favorite.objects.filter(note=note, user=request.user).first()
    if fav:
        fav.delete()
        favorited = False
    else:
        Favorite.objects.create(note=note, user=request.user)
        favorited = True
    return JsonResponse({"id": note.id, "favorited": favorited, "favoriteCount": note.favorites.count()})


# ---------------------------------------------------------------------------
# 评论资源
# ---------------------------------------------------------------------------
@csrf_exempt
@require_http_methods(["GET", "POST"])
def note_comments(request, pk):
    note = Note.objects.filter(pk=pk).first()
    if not note:
        return error(f"编号为 {pk} 的笔记不存在", status=404)

    if request.method == "GET":
        comments = note.comments.select_related("author")
        return JsonResponse({
            "count": comments.count(),
            "results": [comment_dict(c) for c in comments],
        })

    if not request.user.is_authenticated:
        return error("请先登录后再发表评论", status=401)

    body = get_json(request)
    if body is None:
        return error("请求正文不是合法的 JSON")
    content = (body.get("content") or "").strip()
    if not content:
        return error("content 不能为空")
    if len(content) > 500:
        return error("评论内容不能超过 500 字")

    comment = Comment.objects.create(note=note, author=request.user, content=content)
    return JsonResponse(comment_dict(comment), status=201)


@csrf_exempt
@api_login_required
@require_http_methods(["DELETE"])
def comment_item(request, pk):
    comment = Comment.objects.filter(pk=pk).select_related("author").first()
    if not comment:
        return error(f"编号为 {pk} 的评论不存在", status=404)
    if not (comment.author_id == request.user.id or request.user.is_staff):
        return error("只能删除自己的评论", status=403)
    comment.delete()
    return JsonResponse({}, status=204)


# ---------------------------------------------------------------------------
# 标签与统计
# ---------------------------------------------------------------------------
@require_http_methods(["GET"])
def tag_collection(request):
    tags = Tag.objects.annotate(noteCount=Count("notes")).order_by("-noteCount", "name")
    return JsonResponse({
        "count": tags.count(),
        "results": [
            {"id": t.id, "name": t.name, "description": t.description, "noteCount": t.noteCount}
            for t in tags
        ],
    })


@require_http_methods(["GET"])
def stats(request):
    notes = Note.objects.all()
    return JsonResponse({
        "users": User.objects.filter(is_active=True).count(),
        "notes": notes.count(),
        "tags": Tag.objects.count(),
        "comments": Comment.objects.count(),
        "likes": Like.objects.count(),
        "favorites": Favorite.objects.count(),
        "views": sum(notes.values_list("views", flat=True)),
    })


# ---------------------------------------------------------------------------
# 编辑器插图上传：/api/v1/upload/image/
# ---------------------------------------------------------------------------
@csrf_exempt
@api_login_required
@require_http_methods(["POST"])
def upload_image(request):
    upload = request.FILES.get("image")
    if not upload:
        return error("请通过 image 字段上传图片")
    problem = validate_image(upload)
    if problem:
        return error(problem)

    ext = os.path.splitext(upload.name)[1].lower() or ".png"
    if ext not in (".jpg", ".jpeg", ".png", ".gif", ".webp"):
        ext = ".png"
    rel_dir = f"editor/{timezone.now():%Y%m}"
    filename = uuid.uuid4().hex + ext
    from django.conf import settings

    abs_dir = settings.MEDIA_ROOT / rel_dir
    abs_dir.mkdir(parents=True, exist_ok=True)
    with open(abs_dir / filename, "wb") as fh:
        for chunk in upload.chunks():
            fh.write(chunk)

    url = f"{settings.MEDIA_URL}{rel_dir}/{filename}"
    return JsonResponse({"url": url, "width": None, "height": None}, status=201)
