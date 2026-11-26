# -*- coding: utf-8 -*-
"""
waitress 启动脚本（课程第 10 章部署方式）

用法：python run_waitress.py
默认监听 0.0.0.0:8000，局域网内其它设备可通过 http://本机IP:8000/ 访问。

说明：
- 生产环境推荐由 Nginx 负责 /static/ 与 /media/ 的静态文件分发，
  本脚本为方便本机演示，额外挂了一个轻量媒体文件中间件；
- Nginx 配置示例见 deploy/nginx.conf。
"""

import os
import mimetypes
from urllib.parse import unquote
from wsgiref.util import FileWrapper

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "studynotes.settings")

import django

django.setup()

from django.conf import settings
from django.contrib.staticfiles.handlers import StaticFilesHandler
from django.core.wsgi import get_wsgi_application
from waitress import serve

BASE_APP = StaticFilesHandler(get_wsgi_application())


class MediaFileMiddleware:
    """把 /media/ 请求映射到 MEDIA_ROOT，仅用于本机演示。"""

    def __init__(self, app, prefix, root):
        self.app = app
        self.prefix = prefix
        self.root = os.path.abspath(root)

    def __call__(self, environ, start_response):
        path = environ.get("PATH_INFO", "")
        if path.startswith(self.prefix):
            rel = unquote(path[len(self.prefix):])
            full = os.path.abspath(os.path.join(self.root, rel))
            if full.startswith(self.root) and os.path.isfile(full):
                content_type, _ = mimetypes.guess_type(full)
                content_type = content_type or "application/octet-stream"
                size = os.path.getsize(full)
                start_response("200 OK", [
                    ("Content-Type", content_type),
                    ("Content-Length", str(size)),
                    ("Cache-Control", "max-age=3600"),
                ])
                return FileWrapper(open(full, "rb"))
            start_response("404 Not Found", [("Content-Type", "text/plain; charset=utf-8")])
            return [b"404 Not Found"]
        return self.app(environ, start_response)


application = MediaFileMiddleware(BASE_APP, settings.MEDIA_URL, settings.MEDIA_ROOT)

if __name__ == "__main__":
    host = os.environ.get("WAITRESS_HOST", "0.0.0.0")
    port = int(os.environ.get("WAITRESS_PORT", "8000"))
    print(f"waitress serving on http://{host}:{port}/  (Ctrl+C 停止)")
    serve(application, host=host, port=port, threads=8)
