import markdown
import datetime
import os
import glob
import re
import shutil
import sys

REVERSE_ORDER = True  # True表示按时间倒序排序

WEEKDAY_MAP = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]


def convert(base_folder="myself", script_dir=None, work_dir=None):
    """
    将 markdown 日记转换为 HTML。
    script_dir: 模板/资源文件所在目录（打包后为 sys._MEIPASS，否则为脚本目录）
    work_dir:   日记数据根目录（默认为当前工作目录）
    """
    if script_dir is None:
        script_dir = os.path.dirname(os.path.abspath(__file__))
    if work_dir is None:
        work_dir = os.getcwd()

    template_file = os.path.join(script_dir, "html", "template.html")
    if not os.path.exists(template_file):
        raise FileNotFoundError(f"模板文件不存在: {template_file}")

    with open(template_file, "r", encoding="utf-8") as f:
        template = f.read()

    input_folder = os.path.join(work_dir, base_folder, "markdown")
    output_dir = os.path.join(work_dir, base_folder, "html")
    pictures_folder = os.path.join(output_dir, "Pictures")

    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(pictures_folder, exist_ok=True)

    diaries_html = []

    filepaths = sorted(glob.glob(os.path.join(input_folder, "**/*.md"), recursive=True))
    if REVERSE_ORDER:
        filepaths = list(reversed(filepaths))

    for filepath in filepaths:
        filename = os.path.basename(filepath)
        name, _ = os.path.splitext(filename)

        with open(filepath, "r", encoding="utf-8") as f:
            diary_md = f.read()

        diary_md = re.sub(r'^\s*.*\n', '', diary_md, count=1)

        for md_img_match in re.findall(r'!\[.*?\]\((.*?)\)', diary_md):
            img_name = os.path.basename(md_img_match)
            img_base = os.path.splitext(img_name)[0]
            img_dir = os.path.join(os.path.dirname(filepath), os.path.dirname(md_img_match))
            original_img_path = os.path.join(os.path.dirname(filepath), md_img_match)

            # 找不到时尝试其他扩展名（服务器可能返回 png 但 markdown 记的是 jpg）
            actual_img_name = img_name
            if not os.path.exists(original_img_path):
                for ext in ['.jpg', '.png', '.jpeg', '.gif', '.webp']:
                    candidate = os.path.join(img_dir, img_base + ext)
                    if os.path.exists(candidate):
                        original_img_path = candidate
                        actual_img_name = img_base + ext
                        break

            if os.path.exists(original_img_path):
                target_img_path = os.path.join(pictures_folder, actual_img_name)
                if not os.path.exists(target_img_path):
                    shutil.copy2(original_img_path, target_img_path)

            diary_md = diary_md.replace(md_img_match, f"./Pictures/{actual_img_name}")

        diary_html = markdown.markdown(diary_md, extensions=["fenced_code", "tables", "nl2br"])

        try:
            date = datetime.datetime.strptime(name, "%Y-%m-%d").date()
        except Exception:
            date = datetime.date.today()

        weekday = WEEKDAY_MAP[date.weekday()]

        article = f"""
<article class="diary">
  <header class="meta">
    <div class="date">{date}</div>
    <div class="weekday">{weekday}</div>
  </header>
  <h1 class="title"></h1>
  <section class="content">{diary_html}</section>
</article>
"""
        diaries_html.append(article)

    output_file = os.path.join(output_dir, "diaries.html")
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(template.replace("{{CONTENT_HTML}}", "\n".join(diaries_html)))

    for fname in ["logo.png", "background.png"]:
        src = os.path.join(script_dir, "html", fname)
        dst = os.path.join(output_dir, fname)
        if os.path.exists(src):
            shutil.copy2(src, dst)

    print(f"[INFO] 已生成 {output_file}")


if __name__ == "__main__":
    base_folder = sys.argv[1] if len(sys.argv) > 1 else "myself"
    convert(base_folder)
