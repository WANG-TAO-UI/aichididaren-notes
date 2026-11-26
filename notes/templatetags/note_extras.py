# -*- coding: utf-8 -*-
"""模板小工具：根据用户名生成稳定的头像底色，供列表与评论区复用。"""

import hashlib

from django import template

register = template.Library()

PALETTE = [
    "#2f5d50", "#8a5a44", "#4a5d8a", "#6d5a8a",
    "#7a6a3a", "#3f6d6d", "#8a4a5a", "#546b4a",
]


@register.filter
def avatar_color(username):
    digest = hashlib.md5((username or "").encode("utf-8")).hexdigest()
    return PALETTE[int(digest[:8], 16) % len(PALETTE)]


@register.filter
def first_char(username):
    return (username or "?")[:1].upper()
