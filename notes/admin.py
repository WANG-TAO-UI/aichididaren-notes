# -*- coding: utf-8 -*-
"""Django 原生后台注册：管理员可在 /admin/ 直接维护数据。"""

from django.contrib import admin

from .models import Comment, Favorite, Like, Note, Tag


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name", "description", "created")
    search_fields = ("name",)


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "views", "created", "updated")
    list_filter = ("tags", "author", "created")
    search_fields = ("title", "content")
    filter_horizontal = ("tags",)
    date_hierarchy = "created"
    readonly_fields = ("views", "created", "updated")


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("author", "note", "content", "created")
    search_fields = ("content", "author__username")


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ("user", "note", "created")
    search_fields = ("user__username", "note__title")


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ("user", "note", "created")
    search_fields = ("user__username", "note__title")
