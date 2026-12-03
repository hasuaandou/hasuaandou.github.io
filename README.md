# hasua 的日志

纯静态日志站，没有任何前端框架、没有后端、没有数据库。

## 写日志

### 方式一：网页直接写（推荐）

打开站点的 **写日志** 页：

```
https://hasua.ccwu.cc/write.html
```

- 打开页面**永远是空白页**，不会自动灌入旧内容
- 草稿自动存在浏览器本地，关掉再打开还在；点「草稿」里的条目才会载入
- 每份草稿独立保存，不会互相覆盖；发布成功后对应草稿会自动删掉
- 可以**下载 .md** 或**复制**，手动放进 `logs/`
- 配一次 GitHub Token 后，可以**直接点「发布到网站」**

**配 Token 的方法**（只需一次）：

1. 打开 https://github.com/settings/personal-access-tokens/new
2. Token name 随便填，Expiration 选个长的
3. **Repository access → Only select repositories → 只勾 `hasuaandou.github.io`**
4. **Permissions → Repository permissions → Contents → Read and write**
5. 其余全部留空，点 Generate
6. 复制生成的 `github_pat_...`，粘到网页的 Token 框里

Token 只存在你自己浏览器的 localStorage 里，不会上传到任何地方。

### 方式二：命令行

在 `logs/` 下新建一个文件，文件名必须是 `YYYY-MM-DD.md`：

```markdown
# 标题写在这里

正文。

## 小标题

- 列表项
- 列表项

> 引用

**粗体**、*斜体*、`行内代码`

```bash
代码块
```
```

然后构建：

```bash
python3 build.py
```

## 发布

```bash
./publish.sh "今天写了点什么"
```

它会构建 + 提交 + 推送。GitHub Pages 几十秒后自动生效。

## 支持的语法

- `#` 到 `######` 标题
- `-` `*` `+` 无序列表，`1.` 有序列表
- `>` 引用
- ``` 围栏代码块
- `---` 分隔线
- `**粗体**` `*斜体*` `~~删除线~~` `` `代码` ``
- `[文字](链接)` `![说明](图片地址)`
- 裸 URL 不自动转链接，要写成 `[文字](url)`

## 文件结构

```
.
├── build.py          构建脚本（只用 Python 标准库）
├── publish.sh        构建 + 推送
├── logs/             日志源文件（Markdown，你写这个）
│   └── YYYY-MM-DD.md
├── posts/            构建产物（自动生成，别手改）
│   └── YYYY-MM-DD.html
├── index.html        首页（自动生成）
└── CNAME             自定义域名
```

## 注意

- **这个仓库是公开的**，页面内容任何人都能看到。不要写密码、内网 IP、账号、密钥等敏感信息。
- `index.html` 和 `posts/` 是生成的，改它们没有意义，下次构建会被覆盖。
- 想改样式，改 `build.py` 里的 `CSS` 变量。
- 想改站名，改 `build.py` 里的 `SITE_TITLE` 和 `SITE_SUB`。

## 协作注意

**网页发布是直接调用 GitHub API 写入远程的，不经过本地副本。**

所以任何在本地进行的操作（改代码、跑 `publish.sh`、手动提交）都必须先同步：

```bash
git pull --ff-only
```

`publish.sh` 已经内置了这一步。但如果你手动执行 `git commit` / `git push`，
务必先 pull，否则会因落后于远程而被拒绝，甚至造成分叉。

判断是否落后：

```bash
git fetch origin && git status   # 看 "behind" 数字
```
