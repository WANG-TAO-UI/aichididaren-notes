# -*- coding: utf-8 -*-
"""
初始化演示数据：python manage.py seed_demo

创建 4 个演示账号、6 篇富文本笔记、若干标签、评论、点赞与收藏，
用于课程验收时的功能演示。命令可重复执行，不会重复插入笔记。
"""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from notes.models import Comment, Favorite, Like, Note, Tag

User = get_user_model()

USERS = [
    ("admin", "admin123", "admin@example.com", True, True),
    ("qiuxiu", "123456", "qiuxiu@example.com", False, False),
    ("chenxi", "123456", "chenxi@example.com", False, False),
    ("linan", "123456", "linan@example.com", False, False),
]

NOTES = [
    {
        "title": "高数期末复习：极限与洛必达法则的适用条件",
        "author": "qiuxiu",
        "tags": ["高等数学", "期末复习", "易错点"],
        "cover": "covers/seed/math.jpg",
        "views": 186,
        "days": 6,
        "content": """
<p>期末复习时最容易丢分的，不是不会求导，而是<strong>没有先检查洛必达的适用条件</strong>。这篇把判断流程整理成一张可以带进考场的清单。</p>
<h2>一、先确认是不是「0/0」或「∞/∞」</h2>
<p>只有这两类未定式才能直接使用洛必达法则。遇到 <code>0·∞</code>、<code>∞-∞</code>、<code>1^∞</code> 时，要先把式子变形：通分、取倒数、取对数，把它们转化成商的形式。</p>
<blockquote><p>易错点：是对<strong>分子、分母分别求导</strong>，不是对整个分式用商的求导法则。</p></blockquote>
<h2>二、三步检查</h2>
<ol>
<li>代入极限点，确认型别是 0/0 或 ∞/∞；</li>
<li>在极限点的去心邻域内，分子分母都可导，且分母的导数不为 0；</li>
<li>求导后的极限存在（或为无穷大），否则洛必达失效，要换方法。</li>
</ol>
<h3>一道典型例题</h3>
<p>求 <code>lim(x→0) (x - sin x) / x³</code>。连续使用三次洛必达，得到 1/6：</p>
<pre><code>lim (x - sin x) / x^3
= lim (1 - cos x) / 3x^2
= lim sin x / 6x
= 1/6</code></pre>
<h2>三、能等价替换就先替换</h2>
<p>例如 <code>sin x ~ x</code>、<code>1 - cos x ~ x²/2</code>。先做等价无穷小替换，再考虑洛必达，计算量通常会小一半。</p>
<p>最后提醒：极限题写完后回代检查一遍型别，别把「已定型」也拿去做洛必达。</p>
""",
    },
    {
        "title": "Django ORM 查询笔记：filter、annotate 与 select_related",
        "author": "chenxi",
        "tags": ["Django", "Python", "数据库"],
        "cover": "covers/seed/django.jpg",
        "views": 142,
        "days": 4,
        "content": """
<p>ORM 用熟了，难点往往不是语法，而是<strong>什么时候会多查一次数据库</strong>。这篇记录三个最常用的查询模式。</p>
<h2>一、filter 与 exclude</h2>
<p>筛选标签为 Django 的笔记，多对多查询要记得 <code>distinct()</code>，否则同一篇笔记可能因为多个匹配标签出现多次：</p>
<pre><code>Note.objects.filter(tags__name="Django").distinct()</code></pre>
<h2>二、annotate 做聚合统计</h2>
<p>按点赞数排序取前五篇，用 <code>Count</code> 聚合，而不是在 Python 里循环：</p>
<pre><code>from django.db.models import Count

Note.objects.annotate(like_total=Count("likes")) \\
    .order_by("-like_total")[:5]</code></pre>
<blockquote><p>记住：<code>annotate</code> 里的 <code>Count</code> 是聚合；需要「条件计数」时要用 <code>filter=Q(...)</code>，不要写进 <code>filter()</code> 链。</p></blockquote>
<h2>三、select_related 与 prefetch_related</h2>
<ul>
<li><code>select_related</code>：外键、一对一，生成 SQL JOIN，一次查询完成；</li>
<li><code>prefetch_related</code>：多对多、反向外键，分两次查询后在 Python 中拼装。</li>
</ul>
<p>列表页里同时用到作者和标签时，两个一起加，能把 N+1 次查询压到 3 次以内。</p>
""",
    },
    {
        "title": "数据库三大范式：用一张「学生选课表」讲清楚",
        "author": "linan",
        "tags": ["数据库", "课程笔记", "期末复习"],
        "cover": "covers/seed/database.jpg",
        "views": 97,
        "days": 9,
        "content": """
<p>范式不是为了「看起来规范」，而是为了减少<strong>插入、更新、删除异常</strong>。用一张学生选课大表，把 1NF、2NF、3NF 串起来。</p>
<h2>反例：所有字段塞进一张表</h2>
<p>学号、姓名、课程号、课程名、成绩、系名、系主任，全部放在 <code>student_course</code> 一张表里。问题是：同一个系主任会被重复存储很多行，改一次要改很多处。</p>
<h2>第一范式（1NF）：字段不可再分</h2>
<p>「联系方式」如果写成「手机号/邮箱」拼在一起的字符串，就不满足 1NF。拆成两列，或拆到单独的表中。</p>
<h2>第二范式（2NF）：消除部分函数依赖</h2>
<p>在联合主键（学号，课程号）下，姓名只依赖学号，课程名只依赖课程号，这就是部分依赖。拆分方案：</p>
<ul>
<li>学生表：学号、姓名、系号；</li>
<li>课程表：课程号、课程名；</li>
<li>成绩表：学号、课程号、成绩。</li>
</ul>
<h2>第三范式（3NF）：消除传递依赖</h2>
<p>学生表中「系号 → 系名 → 系主任」是传递依赖。把系号、系名、系主任拆成独立的系表，学生表只保留系号。</p>
<blockquote><p>实际项目里不必教条地追求最高范式，但至少要能解释清楚：为什么这张表要拆、拆完解决了什么异常。</p></blockquote>
<p>做课程设计写 ER 图时，可以先画出实体，再检查每个非主属性是否只依赖主键。</p>
""",
    },
    {
        "title": "英语四级高频词根：从 spect 到 vis，一次记住一串词",
        "author": "qiuxiu",
        "tags": ["英语", "记忆方法"],
        "views": 64,
        "days": 3,
        "content": """
<p>背单词最怕「一个一个背」。把同词根的词放在一起，记忆量会明显下降。</p>
<h2>spect / spic = 看</h2>
<ul>
<li><strong>inspect</strong>：向内看 → 检查、视察；</li>
<li><strong>respect</strong>：反复看 → 尊重；</li>
<li><strong>prospect</strong>：向前看 → 前景；</li>
<li><strong>suspicious</strong>：从下往上偷看 → 可疑的。</li>
</ul>
<h2>vis / vid = 看</h2>
<ul>
<li><strong>visible</strong>：看得见的；</li>
<li><strong>vision</strong>：视力、视野；</li>
<li><strong>evident</strong>：看得出来的 → 明显的；</li>
<li><strong>supervise</strong>：从上面看 → 监督。</li>
</ul>
<blockquote><p>词根记忆法的关键不是背词根表，而是遇到生词时主动拆一次：前缀 + 词根 + 后缀，猜个大概再去查。</p></blockquote>
<h2>我的复习节奏</h2>
<ol>
<li>早上用 10 分钟过一遍词根家族；</li>
<li>晚上做一篇阅读，把遇到的同根词标出来；</li>
<li>周末只复习「标记过两次以上」的词。</li>
</ol>
""",
    },
    {
        "title": "计算机网络：三次握手为什么不是两次",
        "author": "linan",
        "tags": ["计算机网络", "课程笔记", "面试"],
        "cover": "covers/seed/network.jpg",
        "views": 121,
        "days": 7,
        "content": """
<p>面试常问「为什么是三次握手」，标准答案不是背流程，而是理解：<strong>双方都要确认自己的发送能力和接收能力被对方知道</strong>。</p>
<h2>三次握手的动作</h2>
<ol>
<li>客户端发送 SYN，携带自己的初始序号 seq=x；</li>
<li>服务器回复 SYN+ACK，seq=y，ack=x+1；</li>
<li>客户端回复 ACK，ack=y+1，连接建立。</li>
</ol>
<h2>如果只握手两次会发生什么</h2>
<p>客户端一个「旧的 SYN」在网络中延迟到达服务器。服务器收到后直接认为连接建立，分配资源并等待数据；但客户端并不想建立连接，服务器就白白占用了一个连接槽。</p>
<p>第三次握手的 ACK，本质上是让服务器确认「客户端确实收到了我的 SYN，并且此刻仍然想连接」。</p>
<h2>为什么不是四次</h2>
<p>服务器把 ACK 和 SYN 合并在同一个报文里发送，所以四次动作合并成三次。TCP 是全双工协议，两个方向各需要一次 SYN 和一次 ACK，逻辑上正好三次。</p>
<blockquote><p>记忆抓手：两次只能确认「我能发、你能收」；三次才能让双方都确认「我能发你能收，你能发我也能收」。</p></blockquote>
""",
    },
    {
        "title": "Git 常用命令，以及一次误删分支的复盘",
        "author": "chenxi",
        "tags": ["Git", "工具", "复盘"],
        "views": 88,
        "days": 2,
        "content": """
<p>上周清理分支时手快执行了 <code>git branch -D feature/login</code>，把还没合并的提交一起删掉了。记录下来，提醒自己，也提醒看到这篇的人。</p>
<h2>现场还原</h2>
<pre><code>git branch -D feature/login
# Deleted branch feature/login (was 3f2a1c9)</code></pre>
<h2>补救：reflog 找回来</h2>
<p>只要提交对象还没被 GC，<code>git reflog</code> 里就有记录。用删除时输出的 commit 号恢复：</p>
<pre><code>git reflog
git checkout -b feature/login 3f2a1c9</code></pre>
<blockquote><p><code>-D</code> 会强制删除未合并分支；删之前先跑 <code>git branch --merged</code>，确认没有未合并的提交。</p></blockquote>
<h2>常用命令清单</h2>
<ul>
<li><code>git switch -c feature/x</code>：新建并切换分支；</li>
<li><code>git log --oneline --graph --all</code>：看分叉结构；</li>
<li><code>git restore --staged file</code>：取消暂存；</li>
<li><code>git clean -nd</code>：先预览将被删除的未跟踪文件。</li>
</ul>
<p>结论：危险命令先用「预览参数」跑一遍，比如 <code>-n</code> / <code>--dry-run</code>。</p>
""",
    },
]

COMMENTS = [
    ("chenxi", 0, "洛必达失效的情况举得很清楚，我上次就是求导后极限不存在还在硬算。"),
    ("linan", 0, "等价无穷小那一段建议再补一个例题，期末真的很容易忘。"),
    ("qiuxiu", 1, "select_related 和 prefetch_related 的区别终于理顺了。"),
    ("linan", 2, "用选课表讲范式比课本好懂，已收藏。"),
    ("chenxi", 4, "第三次握手那段解释得很到位，面试可以直接用。"),
    ("qiuxiu", 5, "reflog 真的是后悔药，我也靠它救过一次。"),
]

TAG_DESCRIPTIONS = {
    "高等数学": "极限、导数与积分的复习笔记，重点记录易错条件。",
    "期末复习": "考前梳理的知识清单与题型总结。",
    "易错点": "那些一看就会、一考就错的坑。",
    "Django": "Django 框架、ORM、模板与部署相关实践。",
    "Python": "语法、标准库与自动化脚本的学习记录。",
    "数据库": "SQL、范式、索引与事务的课堂笔记。",
    "课程笔记": "按课堂进度整理的系统性笔记。",
    "英语": "词汇、语法与四六级备考方法。",
    "记忆方法": "把零散知识组织成可复用结构的技巧。",
    "计算机网络": "协议、握手过程与网络排障的学习记录。",
    "面试": "面经、常见问题与答题思路。",
    "Git": "版本控制、分支管理与协作流程。",
    "工具": "提升效率的软件与命令行工具。",
    "复盘": "对一次实践或事故的回顾与改进。",
}


class Command(BaseCommand):
    help = "初始化演示账号、笔记、标签、评论、点赞与收藏"

    def handle(self, *args, **options):
        # 1. 用户
        for username, password, email, is_staff, is_superuser in USERS:
            user, created = User.objects.get_or_create(
                username=username,
                defaults={"email": email, "is_staff": is_staff, "is_superuser": is_superuser},
            )
            if created:
                user.set_password(password)
                if is_staff:
                    user.is_staff = True
                    user.is_superuser = is_superuser
                user.save()
                self.stdout.write(f"  创建用户 {username}")
            else:
                self.stdout.write(f"  用户 {username} 已存在，跳过")

        # 2. 笔记
        created_notes = []
        for index, item in enumerate(NOTES):
            author = User.objects.get(username=item["author"])
            note, created = Note.objects.get_or_create(
                title=item["title"],
                defaults={
                    "author": author,
                    "content": item["content"].strip(),
                    "views": item["views"],
                    "created": timezone.now() - timedelta(days=item["days"]),
                },
            )
            if created:
                cover = item.get("cover")
                from django.conf import settings

                if cover and (settings.MEDIA_ROOT / cover).exists():
                    note.cover = cover
                    note.save(update_fields=["cover"])
                # 让 updated 贴近 created，而不是全部显示为“刚刚”
                Note.objects.filter(pk=note.pk).update(updated=note.created)
                self.stdout.write(f"  创建笔记《{note.title}》")
            else:
                self.stdout.write(f"  笔记《{note.title}》已存在，跳过")

            tags = []
            for name in item["tags"]:
                tag, _ = Tag.objects.get_or_create(name=name)
                tags.append(tag)
            note.tags.set(tags)
            created_notes.append(note)

        # 3. 标签说明
        for name, desc in TAG_DESCRIPTIONS.items():
            Tag.objects.filter(name=name, description="").update(description=desc)

        # 4. 评论
        for username, note_index, content in COMMENTS:
            if note_index >= len(created_notes):
                continue
            note = created_notes[note_index]
            Comment.objects.get_or_create(note=note, author=User.objects.get(username=username), content=content)

        # 5. 点赞与收藏（用固定组合，保证结果可复现）
        usernames = [u[0] for u in USERS]
        for note_index, note in enumerate(created_notes):
            for offset, username in enumerate(usernames):
                if (note_index + offset) % 3 == 0:
                    Like.objects.get_or_create(note=note, user=User.objects.get(username=username))
                if (note_index + offset) % 4 == 0:
                    Favorite.objects.get_or_create(note=note, user=User.objects.get(username=username))

        self.stdout.write(self.style.SUCCESS(
            f"完成：{User.objects.count()} 个用户，{Note.objects.count()} 篇笔记，"
            f"{Tag.objects.count()} 个标签，{Comment.objects.count()} 条评论。"
        ))
