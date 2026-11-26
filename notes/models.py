# -*- coding: utf-8 -*-
"""
notes 应用的数据模型（共 5 个业务模型：Tag / Note / Comment / Favorite / Like）

关系设计：
- Note.author  → User：一对多（一个用户可发布多篇笔记）
- Comment.note → Note：一对多（一篇笔记可有多条评论）
- Note.tags    → Tag ：多对多（一篇笔记可打多个标签，一个标签可属于多篇笔记）
- Favorite / Like → Note + User：一对多组合，并用联合唯一约束表达「一人一次」
"""

import os
import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.html import strip_tags


def cover_upload_to(instance, filename):
    """封面图按 年/月 归档，文件名用 uuid 重命名，避免中文名与重名冲突。"""
    ext = os.path.splitext(filename)[1].lower() or ".jpg"
    return f"covers/{timezone.now():%Y%m}/{uuid.uuid4().hex}{ext}"


class Tag(models.Model):
    """标签：与笔记是多对多关系，是站内内容组织与筛选的核心。"""

    name = models.CharField(max_length=30, unique=True, verbose_name="标签名")
    description = models.CharField(max_length=120, blank=True, verbose_name="标签说明")
    created = models.DateTimeField(default=timezone.now, verbose_name="创建时间")

    class Meta:
        verbose_name = "标签"
        verbose_name_plural = "标签"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def note_count(self):
        return self.notes.count()


class Note(models.Model):
    """学习笔记：正文为富文本 HTML，由服务端白名单过滤后入库。"""

    title = models.CharField(max_length=120, verbose_name="标题")
    content = models.TextField(verbose_name="正文（HTML）")
    cover = models.ImageField(upload_to=cover_upload_to, blank=True, null=True, verbose_name="封面图")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notes",
        verbose_name="作者",
    )
    tags = models.ManyToManyField(Tag, related_name="notes", blank=True, verbose_name="标签")
    views = models.PositiveIntegerField(default=0, verbose_name="浏览量")
    created = models.DateTimeField(default=timezone.now, verbose_name="发布时间")
    updated = models.DateTimeField(auto_now=True, verbose_name="更新时间")

    class Meta:
        verbose_name = "笔记"
        verbose_name_plural = "笔记"
        ordering = ["-created"]

    def __str__(self):
        return self.title

    # ---- 派生信息（模板与 API 共用） ----
    def plain_text(self):
        """去掉 HTML 标签后的纯文本，用于摘要与字数统计。"""
        return " ".join(strip_tags(self.content).split())

    def summary(self, length=110):
        text = self.plain_text()
        return text[:length] + ("…" if len(text) > length else "")

    def word_count(self):
        return len(self.plain_text())

    def like_count(self):
        return self.likes.count()

    def favorite_count(self):
        return self.favorites.count()

    def comment_count(self):
        return self.comments.count()

    def is_liked_by(self, user):
        return bool(user and user.is_authenticated and self.likes.filter(user=user).exists())

    def is_favorited_by(self, user):
        return bool(user and user.is_authenticated and self.favorites.filter(user=user).exists())

    def tag_names(self):
        return [t.name for t in self.tags.all()]


class Comment(models.Model):
    """评论：一篇笔记下的讨论，属于「一对多」关系。"""

    note = models.ForeignKey(Note, on_delete=models.CASCADE, related_name="comments", verbose_name="所属笔记")
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="comments", verbose_name="评论人"
    )
    content = models.TextField(max_length=500, verbose_name="评论内容")
    created = models.DateTimeField(default=timezone.now, verbose_name="评论时间")

    class Meta:
        verbose_name = "评论"
        verbose_name_plural = "评论"
        ordering = ["-created"]

    def __str__(self):
        return f"{self.author.username}：{self.content[:20]}"


class Favorite(models.Model):
    """收藏：用户与笔记的「有无」关系，重复收藏只保留一条记录。"""

    note = models.ForeignKey(Note, on_delete=models.CASCADE, related_name="favorites", verbose_name="笔记")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favorites", verbose_name="用户"
    )
    created = models.DateTimeField(default=timezone.now, verbose_name="收藏时间")

    class Meta:
        verbose_name = "收藏"
        verbose_name_plural = "收藏"
        ordering = ["-created"]
        constraints = [
            models.UniqueConstraint(fields=["note", "user"], name="unique_note_user_favorite"),
        ]

    def __str__(self):
        return f"{self.user.username} 收藏了《{self.note.title}》"


class Like(models.Model):
    """点赞：与收藏结构一致，但语义是「赞一下」，同样有联合唯一约束。"""

    note = models.ForeignKey(Note, on_delete=models.CASCADE, related_name="likes", verbose_name="笔记")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="likes", verbose_name="用户"
    )
    created = models.DateTimeField(default=timezone.now, verbose_name="点赞时间")

    class Meta:
        verbose_name = "点赞"
        verbose_name_plural = "点赞"
        ordering = ["-created"]
        constraints = [
            models.UniqueConstraint(fields=["note", "user"], name="unique_note_user_like"),
        ]

    def __str__(self):
        return f"{self.user.username} 点赞了《{self.note.title}》"
