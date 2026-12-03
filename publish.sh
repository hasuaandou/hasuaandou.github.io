#!/bin/bash
# 构建并发布日志站
#
# 用法:
#   ./publish.sh                构建 + 推送
#   ./publish.sh "提交说明"      自定义提交说明
#   ./publish.sh --dry          只构建, 不推送
set -euo pipefail

cd "$(dirname "$0")"

MSG="${1:-更新日志}"
DRY=0
if [ "$MSG" = "--dry" ]; then
  DRY=1
  MSG="更新日志"
fi

echo "==> 同步远程"
# 网页发布的日志是直接写到 GitHub 的, 本地可能已落后。
# 不先拉取就 push 会被拒绝, 所以这里先 ff-only 拉一次。
if git rev-parse --abbrev-ref '@{u}' >/dev/null 2>&1; then
  if ! git pull --ff-only --quiet; then
    echo "!! 拉取失败: 本地有未推送的改动, 或与远程分叉" >&2
    echo "   请先手动处理: git status" >&2
    exit 1
  fi
fi

echo "==> 构建"
python3 build.py

if [ "$DRY" = "1" ]; then
  echo "==> --dry 模式, 跳过推送"
  exit 0
fi

if [ -z "$(git status --porcelain)" ]; then
  echo "==> 没有变化, 不需要推送"
  exit 0
fi

echo "==> 提交"
git add -A
git commit -m "$MSG"

echo "==> 推送"
git push origin main

echo "==> 完成. GitHub Pages 约 30 秒后生效"
echo "    https://hasua.ccwu.cc"
