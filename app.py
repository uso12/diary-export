import os
import uuid
import zipfile
import shutil
import tempfile
import threading
import datetime
import traceback

from flask import Flask, render_template, request, jsonify, send_file, after_this_request
from main import DiaryDownloader, get_resource_dir
import trans

app = Flask(__name__)

jobs = {}
jobs_lock = threading.Lock()


def run_export(job_id, email, password, partner, start_date_str, end_date_str):
    job = jobs[job_id]
    work_dir = job["work_dir"]

    def log(msg):
        print(msg)
        with jobs_lock:
            jobs[job_id]["message"] = msg

    try:
        downloader = DiaryDownloader(email, password, work_dir=work_dir)

        log("正在登录...")
        if not downloader.login():
            with jobs_lock:
                jobs[job_id].update(status="error", error="登录失败，请检查邮箱和密码")
            return

        log("正在获取日记列表...")
        sync_data = downloader.get_sync_data(partner)
        if not sync_data:
            with jobs_lock:
                jobs[job_id].update(status="error", error="获取日记列表失败")
            return

        diaries = sync_data["diaries"]

        if start_date_str:
            try:
                sy, sm = map(int, start_date_str.split("-"))
                sd = datetime.date(sy, sm, 1)
                diaries = [d for d in diaries
                           if datetime.datetime.strptime(d.get("createddate", ""), "%Y-%m-%d").date() >= sd]
            except Exception:
                pass

        if end_date_str:
            try:
                ey, em = map(int, end_date_str.split("-"))
                ed = (datetime.date(ey + 1, 1, 1) if em == 12 else datetime.date(ey, em + 1, 1)) - datetime.timedelta(days=1)
                diaries = [d for d in diaries
                           if datetime.datetime.strptime(d.get("createddate", ""), "%Y-%m-%d").date() <= ed]
            except Exception:
                pass

        sync_data["diaries"] = diaries
        log(f"开始下载 {len(diaries)} 篇日记...")

        if not downloader.download_diaries(sync_data, partner):
            with jobs_lock:
                jobs[job_id].update(status="error", error="日记下载失败")
            return

        log("正在生成 HTML...")
        base_folder = "partner" if partner else "myself"
        trans.convert(base_folder, script_dir=get_resource_dir(), work_dir=work_dir)

        log("正在打包...")
        html_dir = os.path.join(work_dir, base_folder, "html")
        zip_path = os.path.join(work_dir, "diaries.zip")

        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for root, _, files in os.walk(html_dir):
                for fname in files:
                    fpath = os.path.join(root, fname)
                    zf.write(fpath, os.path.relpath(fpath, html_dir))

        with jobs_lock:
            jobs[job_id].update(status="done", message="导出完成！", zip_path=zip_path)

    except Exception as e:
        traceback.print_exc()
        with jobs_lock:
            jobs[job_id].update(status="error", error=str(e))


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/export", methods=["POST"])
def start_export():
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "").strip()
    partner = request.form.get("target") == "2"
    start_date = request.form.get("start_date", "").strip()
    end_date = request.form.get("end_date", "").strip()

    if not email or not password:
        return jsonify({"error": "请填写邮箱和密码"}), 400

    work_dir = tempfile.mkdtemp(prefix="diary_")
    job_id = str(uuid.uuid4())

    with jobs_lock:
        jobs[job_id] = {
            "status": "running",
            "message": "初始化...",
            "error": None,
            "zip_path": None,
            "work_dir": work_dir,
        }

    threading.Thread(
        target=run_export,
        args=(job_id, email, password, partner, start_date, end_date),
        daemon=True,
    ).start()

    return jsonify({"job_id": job_id})


@app.route("/status/<job_id>")
def check_status(job_id):
    with jobs_lock:
        job = jobs.get(job_id)
    if not job:
        return jsonify({"error": "任务不存在"}), 404
    return jsonify({
        "status": job["status"],
        "message": job["message"],
        "error": job.get("error"),
    })


@app.route("/download/<job_id>")
def download(job_id):
    with jobs_lock:
        job = jobs.get(job_id)

    if not job or job["status"] != "done":
        return "任务未完成", 404

    zip_path = job["zip_path"]
    work_dir = job["work_dir"]

    @after_this_request
    def cleanup(response):
        try:
            shutil.rmtree(work_dir, ignore_errors=True)
            with jobs_lock:
                jobs.pop(job_id, None)
        except Exception:
            pass
        return response

    return send_file(zip_path, as_attachment=True, download_name="diaries.zip")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
