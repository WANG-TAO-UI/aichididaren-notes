# -*- coding: utf-8 -*-
"""网页端路由。"""

from django.urls import path

from . import accounts_views, views

app_name = "notes"

urlpatterns = [
    path("", views.home, name="home"),
    path("tags/", views.tag_index, name="tags"),
    path("notes/new/", views.note_create, name="note_create"),
    path("notes/<int:pk>/", views.note_detail, name="note_detail"),
    path("notes/<int:pk>/edit/", views.note_edit, name="note_edit"),
    path("notes/<int:pk>/delete/", views.note_delete, name="note_delete"),
    path("notes/<int:pk>/comment/", views.comment_create, name="comment_create"),
    path("my-notes/", views.my_notes, name="my_notes"),
    path("favorites/", views.favorites, name="favorites"),
    path("profile/", views.profile, name="profile"),
    path("manage/", views.dashboard, name="dashboard"),
    path("api-docs/", views.api_docs, name="api_docs"),
]
