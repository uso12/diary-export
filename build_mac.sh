#!/bin/bash
set -e

echo "=== 安装依赖 ==="
pip3 install pyinstaller requests tqdm pycryptodome markdown

echo ""
echo "=== 开始打包 ==="
pyinstaller --onefile \
  --add-data "html:html" \
  --hidden-import=Crypto \
  --hidden-import=Crypto.Cipher \
  --hidden-import=Crypto.Cipher.AES \
  --hidden-import=markdown.extensions.fenced_code \
  --hidden-import=markdown.extensions.tables \
  --hidden-import=markdown.extensions.nl2br \
  --name "日记导出" \
  main.py

echo ""
if [ -f "dist/日记导出" ]; then
    echo "构建成功！"
    echo "可执行文件：dist/日记导出"
    echo ""
    echo "使用方法："
    echo "  1. 把 dist/日记导出 复制到任意文件夹"
    echo "  2. 终端中运行：./日记导出"
    echo "  （首次运行可能需要：chmod +x 日记导出）"
else
    echo "构建失败，请检查上方错误信息"
    exit 1
fi
