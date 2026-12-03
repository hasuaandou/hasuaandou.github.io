#!/usr/bin/env python3
"""把 logs/*.md 构建成静态站点。

用法:
    python3 build.py

产出:
    index.html         日志列表(倒序, 带搜索)
    posts/<日期>.html   每篇日志的独立页面

无第三方依赖, 只用标准库。

注意: 这个仓库是公开的, 站点内容任何人都能看到。
      不要往 logs/ 里写密码、内网 IP、账号等敏感信息。
"""
import html
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOGS = ROOT / "logs"
POSTS = ROOT / "posts"

SITE_TITLE = "hasua 的日志"
SITE_SUB = "随手记下的事"

# 每次构建写入 HTML 的缓存版本号, 让浏览器拿新文件
import time
BUILD_TAG = str(int(time.time()))


# ---------- Markdown 渲染 ----------

def inline(text: str) -> str:
    """处理行内语法。先保护代码片段, 避免被后续正则破坏。"""
    codes = []

    def stash(m):
        codes.append(m.group(1))
        return f"\x00{len(codes) - 1}\x00"

    text = re.sub(r"`([^`]+)`", stash, text)
    text = html.escape(text, quote=False)

    # 图片 ![alt](src)
    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", r'<img src="\2" alt="\1">', text)
    # 链接 [text](url)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', text)
    # 粗体 **x**
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    # 斜体 *x*
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)
    # 删除线 ~~x~~
    text = re.sub(r"~~([^~]+)~~", r"<del>\1</del>", text)

    def unstash(m):
        return "<code>" + html.escape(codes[int(m.group(1))], quote=False) + "</code>"

    return re.sub(r"\x00(\d+)\x00", unstash, text)


def render(md: str) -> str:
    """把 Markdown 转成 HTML。支持标题/列表/引用/代码块/分隔线/链接。"""
    lines = md.split("\n")
    out = []
    i, n = 0, len(lines)

    while i < n:
        line = lines[i]

        # 围栏代码块
        if line.startswith("```"):
            lang = line[3:].strip()
            i += 1
            buf = []
            while i < n and not lines[i].startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            cls = f' class="language-{html.escape(lang)}"' if lang else ""
            body = html.escape("\n".join(buf), quote=False)
            out.append(f"<pre><code{cls}>{body}</code></pre>")
            continue

        # 空行
        if not line.strip():
            i += 1
            continue

        # 分隔线
        if re.match(r"^\s*(-{3,}|\*{3,}|_{3,})\s*$", line):
            out.append("<hr>")
            i += 1
            continue

        # 标题
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{inline(m.group(2).strip())}</h{lvl}>")
            i += 1
            continue

        # 引用
        if line.startswith(">"):
            buf = []
            while i < n and lines[i].startswith(">"):
                buf.append(re.sub(r"^>\s?", "", lines[i]))
                i += 1
            out.append("<blockquote>" + render("\n".join(buf)) + "</blockquote>")
            continue

        # 无序列表
        if re.match(r"^\s*[-*+]\s+", line):
            buf = []
            while i < n and re.match(r"^\s*[-*+]\s+", lines[i]):
                buf.append(re.sub(r"^\s*[-*+]\s+", "", lines[i]))
                i += 1
            items = "".join(f"<li>{inline(x)}</li>" for x in buf)
            out.append(f"<ul>{items}</ul>")
            continue

        # 有序列表
        if re.match(r"^\s*\d+\.\s+", line):
            buf = []
            while i < n and re.match(r"^\s*\d+\.\s+", lines[i]):
                buf.append(re.sub(r"^\s*\d+\.\s+", "", lines[i]))
                i += 1
            items = "".join(f"<li>{inline(x)}</li>" for x in buf)
            out.append(f"<ol>{items}</ol>")
            continue

        # 段落
        buf = []
        stop = re.compile(r"^(#{1,6}\s|```|>|\s*[-*+]\s|\s*\d+\.\s|(-{3,}|\*{3,}|_{3,})\s*$)")
        while i < n and lines[i].strip() and not stop.match(lines[i]):
            buf.append(lines[i].strip())
            i += 1
        out.append("<p>" + inline(" ".join(buf)) + "</p>")

    return "\n".join(out)


def plain(text: str, limit: int = 110) -> str:
    """从 Markdown 提取纯文本摘要。"""
    t = re.sub(r"```.*?```", " ", text, flags=re.S)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"^#{1,6}\s*", "", t, flags=re.M)
    t = re.sub(r"[*_~`>]", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:limit] + ("…" if len(t) > limit else "")


# ---------- 页面模板 ----------

CSS = """
:root {
  --bg: #fbfbfa; --fg: #1f2933; --muted: #6b7280; --line: #e5e7eb;
  --accent: #2563eb; --code-bg: #f3f4f6;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #0f172a; --fg: #e2e8f0; --muted: #94a3b8; --line: #1e293b;
    --accent: #7dd3fc; --code-bg: #1e293b;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0; padding: 2.5rem 1.25rem 6rem;
  background: var(--bg); color: var(--fg);
  font: 16px/1.75 -apple-system, "PingFang SC", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif;
  max-width: 44rem; margin-inline: auto;
  -webkit-text-size-adjust: 100%;
}
a { color: var(--accent); text-decoration: none; }
a:hover { text-decoration: underline; }
header.site { margin-bottom: 2.5rem; padding-bottom: 1.25rem; border-bottom: 1px solid var(--line); }
header.site h1 { font-size: 1.5rem; margin: 0 0 .3rem; letter-spacing: .01em; }
header.site p { margin: 0; color: var(--muted); font-size: .9rem; }
.head-row { display: flex; align-items: flex-start; justify-content: space-between; gap: 1rem; flex-wrap: wrap; }
.write-btn {
  flex: 0 0 auto; display: inline-flex; align-items: center; gap: .35rem;
  padding: .5rem .95rem; font-size: .9rem; border-radius: .45rem;
  background: var(--accent); color: #fff; border: 1px solid var(--accent);
  white-space: nowrap;
}
.write-btn:hover { opacity: .88; text-decoration: none; }
.empty a { color: var(--accent); }
.search {
  width: 100%; margin-bottom: 1.75rem; padding: .6rem .85rem;
  font: inherit; font-size: .95rem; color: var(--fg); background: var(--code-bg);
  border: 1px solid var(--line); border-radius: .5rem; outline: none;
}
.search:focus { border-color: var(--accent); }
ul.posts { list-style: none; padding: 0; margin: 0; }
ul.posts li { padding: 1rem 0; border-bottom: 1px solid var(--line); }
ul.posts li:last-child { border-bottom: none; }
ul.posts .date { font-size: .8rem; color: var(--muted); font-variant-numeric: tabular-nums; }
ul.posts .title { font-size: 1.05rem; font-weight: 600; margin: .1rem 0 .25rem; }
ul.posts .excerpt { font-size: .9rem; color: var(--muted); margin: 0; }
.empty { color: var(--muted); text-align: center; padding: 3rem 0; }
article h1 { font-size: 1.6rem; margin: 0 0 .35rem; line-height: 1.35; }
article .meta { color: var(--muted); font-size: .85rem; margin-bottom: 2rem; }
article h2 { font-size: 1.25rem; margin: 2.25rem 0 .75rem; }
article h3 { font-size: 1.05rem; margin: 1.75rem 0 .5rem; }
article p { margin: .9rem 0; }
article ul, article ol { padding-left: 1.4rem; }
article li { margin: .35rem 0; }
article blockquote {
  margin: 1.2rem 0; padding: .5rem 1rem; color: var(--muted);
  border-left: 3px solid var(--line);
}
article hr { border: none; border-top: 1px solid var(--line); margin: 2rem 0; }
code {
  font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace;
  font-size: .875em; background: var(--code-bg);
  padding: .15em .4em; border-radius: .25rem;
}
pre {
  background: var(--code-bg); padding: 1rem; border-radius: .5rem;
  overflow-x: auto; margin: 1.2rem 0;
}
pre code { background: none; padding: 0; font-size: .85rem; line-height: 1.6; }
img { max-width: 100%; height: auto; border-radius: .35rem; }
nav.pager {
  display: flex; justify-content: space-between; gap: 1rem;
  margin-top: 3.5rem; padding-top: 1.25rem; border-top: 1px solid var(--line);
  font-size: .9rem;
}
nav.pager a { max-width: 48%; }
nav.pager .next { margin-left: auto; text-align: right; }
footer { margin-top: 4rem; color: var(--muted); font-size: .8rem; }
"""


def page(title: str, body: str, extra_head: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html.escape(title)}</title>
<meta name="color-scheme" content="light dark">
<style>{CSS}</style>
{extra_head}</head>
<body>
{body}
</body>
</html>
"""


# ---------- 构建 ----------

def load_posts():
    if not LOGS.is_dir():
        return []
    posts = []
    for path in LOGS.glob("*.md"):
        m = re.match(r"^(\d{4}-\d{2}-\d{2})(?:-(\d+))?$", path.stem)
        if not m:
            print(f"跳过(文件名不是 YYYY-MM-DD 或 YYYY-MM-DD-N): {path.name}", file=sys.stderr)
            continue
        raw = path.read_text(encoding="utf-8")
        lines = raw.split("\n")
        title = path.stem
        if lines and lines[0].startswith("# "):
            title = lines[0][2:].strip()
            body_md = "\n".join(lines[1:])
        else:
            body_md = raw
        posts.append({
            "slug": path.stem,
            "date": m.group(1),
            "seq": int(m.group(2) or 0),
            "title": title,
            "md": body_md,
            "excerpt": plain(body_md),
        })
    # 日期倒序; 同日多篇按序号倒序
    posts.sort(key=lambda p: (p["date"], p["seq"]), reverse=True)
    return posts


def build():
    posts = load_posts()
    POSTS.mkdir(exist_ok=True)

    # 清理已删除日志对应的旧页面
    keep = {f"{p['slug']}.html" for p in posts}
    for old in POSTS.glob("*.html"):
        if old.name not in keep:
            old.unlink()

    # 生成每篇日志
    for idx, p in enumerate(posts):
        newer = posts[idx - 1] if idx > 0 else None
        older = posts[idx + 1] if idx + 1 < len(posts) else None
        pager = []
        if older:
            pager.append(f'<a class="prev" href="{older["slug"]}.html">← {older["date"]}</a>')
        if newer:
            pager.append(f'<a class="next" href="{newer["slug"]}.html">{newer["date"]} →</a>')
        nav = f'<nav class="pager">{"".join(pager)}</nav>' if pager else ""

        body = f"""<article>
<h1>{html.escape(p['title'])}</h1>
<div class="meta">{p['date']} · <a href="../index.html">全部日志</a> · <a href="../write.html?edit={p['slug']}&amp;v={BUILD_TAG}">编辑</a></div>
{render(p['md'])}
</article>
{nav}
<footer>写于本机, 由 build.py 生成静态页面。</footer>"""

        (POSTS / f"{p['slug']}.html").write_text(
            page(f"{p['title']} · {SITE_TITLE}", body), encoding="utf-8"
        )

    # 生成索引
    if posts:
        items = []
        for p in posts:
            items.append(
                f'<li><div class="date">{p["date"]}</div>'
                f'<div class="title"><a href="posts/{p["slug"]}.html">{html.escape(p["title"])}</a></div>'
                f'<p class="excerpt">{html.escape(p["excerpt"])}</p>'
                f'<p class="excerpt" style="margin-top:.4rem;font-size:.8rem">'
                f'<a href="write.html?edit={p["slug"]}&amp;v={BUILD_TAG}">编辑</a></p></li>'
            )
        listing = '<ul class="posts" id="list">\n' + "\n".join(items) + "\n</ul>"
    else:
        listing = f'<p class="empty">还没有日志。<a href="write.html?v={BUILD_TAG}">写第一篇</a></p>'

    body = f"""<header class="site">
<div class="head-row">
<div>
<h1>{SITE_TITLE}</h1>
<p>{SITE_SUB} · 共 {len(posts)} 篇</p>
</div>
<a class="write-btn" href="write.html?v={BUILD_TAG}">✎ 写日志</a>
</div>
</header>
<input class="search" id="q" type="search" placeholder="搜索标题或内容…" autocomplete="off">
{listing}
<script>
(function () {{
  var q = document.getElementById('q');
  var list = document.getElementById('list');
  if (!q || !list) return;
  var items = Array.prototype.slice.call(list.children);
  q.addEventListener('input', function () {{
    var k = q.value.trim().toLowerCase();
    var shown = 0;
    items.forEach(function (li) {{
      var hit = !k || li.textContent.toLowerCase().indexOf(k) !== -1;
      li.style.display = hit ? '' : 'none';
      if (hit) shown++;
    }});
    var empty = document.getElementById('noresult');
    if (empty) empty.style.display = shown ? 'none' : '';
  }});
}})();
</script>
<p class="empty" id="noresult" style="display:none">没有匹配的日志。</p>
<footer>共 {len(posts)} 篇 · 由 build.py 生成</footer>"""

    (ROOT / "index.html").write_text(page(SITE_TITLE, body), encoding="utf-8")

    print(f"构建完成: {len(posts)} 篇日志")
    for p in posts:
        print(f"  {p['slug']}  {p['title']}")


if __name__ == "__main__":
    build()
