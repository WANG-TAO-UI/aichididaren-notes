# -*- coding: utf-8 -*-
"""
富文本内容白名单过滤。

前端编辑器提交的是 HTML。若原样入库再交给模板 |safe 输出，
粘贴进来的 <script>、onerror= 等就会形成存储型 XSS。
这里用 html.parser 做「只保留白名单标签 + 白名单属性」的服务端清洗，
保证入库的正文结构简单、可预期。
"""

from html import escape
from html.parser import HTMLParser
from urllib.parse import urlparse

ALLOWED_TAGS = {
    "p", "br", "div", "h1", "h2", "h3", "h4",
    "strong", "b", "em", "i", "u", "s", "del",
    "blockquote", "ul", "ol", "li",
    "a", "img", "code", "pre", "hr",
}

VOID_TAGS = {"br", "hr", "img"}

# 这些标签连同内部文字一起丢弃
DROP_CONTENT_TAGS = {"script", "style", "iframe", "object", "embed", "form"}


def _safe_href(value):
    value = (value or "").strip()
    if not value:
        return None
    parsed = urlparse(value)
    if parsed.scheme in ("http", "https", "mailto"):
        return value
    if value.startswith("/") and not value.startswith("//"):
        return value
    return None


def _safe_src(value):
    value = (value or "").strip()
    if not value:
        return None
    parsed = urlparse(value)
    if parsed.scheme in ("http", "https"):
        return value
    if value.startswith("/media/") or value.startswith("/static/"):
        return value
    return None


class _Sanitizer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.stack = []
        self.drop_depth = 0

    # 开始标签
    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in DROP_CONTENT_TAGS:
            self.drop_depth += 1
            return
        if self.drop_depth or tag not in ALLOWED_TAGS:
            return

        clean_attrs = []
        attr_map = dict(attrs)
        if tag == "a":
            href = _safe_href(attr_map.get("href"))
            if href:
                clean_attrs.append(f' href="{escape(href, quote=True)}"')
                clean_attrs.append(' rel="noopener noreferrer" target="_blank"')
        elif tag == "img":
            src = _safe_src(attr_map.get("src"))
            if not src:
                return
            clean_attrs.append(f' src="{escape(src, quote=True)}"')
            alt = (attr_map.get("alt") or "").strip()[:120]
            clean_attrs.append(f' alt="{escape(alt, quote=True)}"')
            clean_attrs.append(' loading="lazy"')

        attr_text = "".join(clean_attrs)
        self.parts.append(f"<{tag}{attr_text}>")
        if tag not in VOID_TAGS:
            self.stack.append(tag)

    def handle_startendtag(self, tag, attrs):
        # <img /> 这类自闭合标签
        self.handle_starttag(tag, attrs)
        if tag.lower() not in VOID_TAGS:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in DROP_CONTENT_TAGS:
            self.drop_depth = max(0, self.drop_depth - 1)
            return
        if self.drop_depth or tag not in ALLOWED_TAGS or tag in VOID_TAGS:
            return
        # 只关闭仍在栈中的标签，避免错位嵌套
        if tag in self.stack:
            while self.stack:
                top = self.stack.pop()
                self.parts.append(f"</{top}>")
                if top == tag:
                    break

    def handle_data(self, data):
        if self.drop_depth:
            return
        self.parts.append(escape(data, quote=False))

    def result(self):
        while self.stack:
            self.parts.append(f"</{self.stack.pop()}>")
        return "".join(self.parts).strip()


def sanitize_html(html_text):
    """返回过滤后的安全 HTML。"""
    parser = _Sanitizer()
    parser.feed(html_text or "")
    parser.close()
    return parser.result()


def html_to_text(html_text):
    """把富文本压成纯文本，用于摘要、搜索与字数统计。"""
    from django.utils.html import strip_tags

    return " ".join(strip_tags(html_text or "").split())
