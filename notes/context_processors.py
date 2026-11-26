# -*- coding: utf-8 -*-
"""模板全局上下文：站点统计与热门标签，供导航栏和页脚复用。"""

from django.contrib.auth import get_user_model
from django.db.models import Count

from .models import Note, Tag, Like


def site_stats(request):
    return {
        "stat_note_count": Note.objects.count(),
        "stat_user_count": get_user_model().objects.filter(is_active=True).count(),
        "stat_tag_count": Tag.objects.count(),
        "stat_like_count": Like.objects.count(),
        "popular_tags": Tag.objects.annotate(cnt=Count("notes")).filter(cnt__gt=0).order_by("-cnt", "name")[:8],
    }
