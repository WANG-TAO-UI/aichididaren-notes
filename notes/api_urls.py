# -*- coding: utf-8 -*-
"""REST API 路由：统一挂在 /api/v1/ 下。"""

from django.urls import path

from . import api

app_name = "api"

urlpatterns = [
    path("notes/", api.notes_collection, name="notes"),
    path("notes/<int:pk>/", api.note_item, name="note"),
    path("notes/<int:pk>/like/", api.note_like_toggle, name="note_like"),
    path("notes/<int:pk>/favorite/", api.note_favorite_toggle, name="note_favorite"),
    path("notes/<int:pk>/comments/", api.note_comments, name="note_comments"),
    path("comments/<int:pk>/", api.comment_item, name="comment"),
    path("tags/", api.tag_collection, name="tags"),
    path("stats/", api.stats, name="stats"),
    path("upload/image/", api.upload_image, name="upload_image"),
]
