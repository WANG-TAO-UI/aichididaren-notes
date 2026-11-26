# 学习笔记分享平台（拾光笔记）

《Web编程技术》课程大作业 · 选题菜单第 14 题：**学习笔记分享平台**（富文本笔记、标签多对多、收藏点赞）。

## 一、技术栈与约束

| 项目 | 采用的方案 |
| --- | --- |
| 后端 | Python 3.12+ / Django 6.1.2 |
| 数据库 | SQLite（`db.sqlite3`） |
| 前端 | Django 模板 + 原生 HTML / CSS / JavaScript（无外部 CDN 依赖） |
| 富文本 | 自研 contenteditable 编辑器 + 服务端 HTML 白名单过滤 |
| 文件上传 | 封面图 + 编辑器插图，均校验图片类型与 5MB 上限 |
| 接口 | `/api/v1/` 下 REST 风格 JSON API |
| 部署 | waitress（WSGI）+ Nginx 反向代理，局域网访问 |

> 本机演示环境为 Python 3.13，代码只使用 3.12 及以上通用语法；如实验室要求严格一致，用 Python 3.12 重建虚拟环境即可。

## 二、功能清单

- 注册、登录、退出；普通用户 / 管理员（`is_staff`）两级权限
- 笔记发布、编辑、删除；富文本排版（标题、加粗、列表、引用、代码块、链接、插图）
- 封面图上传，列表页与详情页展示
- 标签多对多：一稿多标签、标签聚合页、按标签筛选
- 收藏、点赞（网页 AJAX 与 REST API 复用同一套接口）
- 评论（一对多）
- 搜索、最新 / 最热 / 收藏最多排序、分页
- 自定义管理后台：内容删除、标签维护、用户启用/禁用、站点统计
- Django Admin（`/admin/`）作为第二后台入口
- REST API 文档页与在线调试

## 三、快速开始

```powershell
cd F:\爱吃狄大人\web\note-share-platform

# 1. 创建虚拟环境并安装依赖
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt

# 2. 初始化数据库与演示数据
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo

# 3. 启动（waitress，监听 0.0.0.0:8000）
.\.venv\Scripts\python.exe run_waitress.py
```

浏览器访问 <http://127.0.0.1:8000/>；同一局域网设备访问 `http://本机IP:8000/`。

开发调试也可以使用：

```powershell
.\.venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
```

## 四、演示账号

| 角色 | 用户名 | 密码 | 说明 |
| --- | --- | --- | --- |
| 管理员 | `admin` | （请联系管理员获取） | 可进入 `/manage/` 与 `/admin/` |
| 普通用户 | `qiuxiu` | `123456` | 可发布、收藏、点赞、评论 |
| 普通用户 | `chenxi` | `123456` | 演示数据作者 |
| 普通用户 | `linan` | `123456` | 演示数据作者 |

## 五、目录结构

```text
note-share-platform/
├─ manage.py
├─ run_waitress.py            # waitress 启动脚本（含 /media/ 演示中间件）
├─ requirements.txt
├─ README.md
├─ db.sqlite3                 # 已含演示数据
├─ deploy/
│  └─ nginx.conf              # Nginx + waitress 参考配置
├─ studynotes/                # 项目配置
│  ├─ settings.py             # SECRET_KEY 从环境变量/文件读取
│  ├─ urls.py                 # 网页 / 账号 / API / admin 路由汇总
│  └─ wsgi.py
├─ notes/                     # 业务应用
│  ├─ models.py               # 5 个模型：Tag / Note / Comment / Favorite / Like
│  ├─ views.py                # 网页端视图
│  ├─ accounts_views.py       # 注册 / 登录 / 登出
│  ├─ api.py                  # RESTful API
│  ├─ sanitizer.py            # 富文本白名单过滤
│  ├─ urls.py / api_urls.py / accounts_urls.py
│  ├─ admin.py
│  └─ management/commands/seed_demo.py
├─ templates/                 # 11 个页面模板 + base / 403 / 404
├─ static/
│  ├─ css/style.css
│  ├─ js/app.js               # 导航、Toast、点赞收藏、复制链接
│  ├─ js/editor.js            # 富文本编辑器、标签选择、封面上传
│  └─ img/favicon.svg
└─ media/                     # 封面图与编辑器插图
```

## 六、数据模型与关系

| 模型 | 关键字段 | 关系 |
| --- | --- | --- |
| `Tag` | name（唯一）、description | 与 `Note` 多对多 |
| `Note` | title、content(HTML)、cover、views | `author` → User（一对多）；`tags` ↔ Tag（多对多） |
| `Comment` | content、created | `note` → Note（一对多）；`author` → User |
| `Favorite` | created | `note` + `user`，联合唯一约束 |
| `Like` | created | `note` + `user`，联合唯一约束 |

- 联合唯一约束保证「一个用户对一篇笔记最多一条收藏/点赞」；
- 点赞、收藏的切换逻辑：记录存在则删除，不存在则创建。

## 七、REST API

Base URL：`/api/v1/`，请求与响应统一 JSON。

| 方法 | 路径 | 说明 | 权限 |
| --- | --- | --- | --- |
| GET | `/notes/` | 列表，支持 q / tag / sort / page / page_size | 公开 |
| POST | `/notes/` | 发布，字段 title、content、tags | 登录 |
| GET | `/notes/<id>/` | 详情（含完整 HTML 正文） | 公开 |
| PUT / PATCH | `/notes/<id>/` | 全量 / 增量修改 | 作者或管理员 |
| DELETE | `/notes/<id>/` | 删除，204 | 作者或管理员 |
| POST | `/notes/<id>/like/` | 切换点赞 | 登录 |
| POST | `/notes/<id>/favorite/` | 切换收藏 | 登录 |
| GET / POST | `/notes/<id>/comments/` | 评论列表 / 发表评论 | 写需登录 |
| DELETE | `/comments/<id>/` | 删除评论 | 作者或管理员 |
| GET | `/tags/` | 标签及笔记数 | 公开 |
| GET | `/stats/` | 站点统计 | 公开 |
| POST | `/upload/image/` | 编辑器插图，multipart 字段 image | 登录 |

状态码约定：200 / 201 / 204 / 400 / 401 / 403 / 404 / 405；错误统一为 `{"error": "..."}`。

## 八、健壮性与边界处理

- 标题 3～120 字；正文纯文本至少 10 字；标签最多 5 个、单个不超过 30 字
- 标签输入兼容中文逗号、顿号、分号、换行等分隔符，自动去重
- 上传文件校验大小（≤5MB）与真实图片类型（Pillow `verify`）
- 富文本入库前过滤：脚本、iframe、事件属性一律移除，链接仅允许 http/https/mailto
- 未登录访问编辑页跳登录；普通用户访问管理后台返回 403；越权 API 返回 403
- 分页参数非法、页码越界时，网页回退到第 1 页 / API 返回 400
- 删除笔记级联清除评论、点赞、收藏；封面图与正文插图留在 media 目录（演示项目不做回收）
- 空状态页面：无笔记、无收藏、无评论、无标签均有引导文案

## 九、部署说明（Nginx + waitress）

1. `waitress` 监听 `127.0.0.1:8000`：
   ```powershell
   .\.venv\Scripts\python.exe run_waitress.py
   ```
2. 静态文件收集：
   ```powershell
   .\.venv\Scripts\python.exe manage.py collectstatic --noinput
   ```
3. 安装 Nginx（Windows 版），把 `deploy/nginx.conf` 的 `server` 块加入 `http {}`，修改 `alias` 为项目真实路径；
4. 启动 Nginx，访问 `http://本机IP/`，动态请求由 Nginx 转发给 waitress，`/static/`、`/media/` 由 Nginx 直接返回。

> 当前演示直接使用 waitress 监听 `0.0.0.0:8000`（已配置 `/media/` 中间件），局域网可直接访问；Nginx 配置已随源码提供，本机尚未安装 Nginx，故未启动 80 端口代理。

## 十、提交前检查

- 压缩源码时排除 `.venv/`、`__pycache__/`、`*.log`、`.secret_key`
- 保留 `db.sqlite3` 与 `media/covers/seed/` 以便演示
- 课程设计文档（7 章、8～15 页、ER 图 / 用例图 / 流程图）需另行撰写，见任务书第二部分
