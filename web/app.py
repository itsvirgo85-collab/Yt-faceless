#!/usr/bin/env python3
"""YouTube Faceless Automation — dashboard server (standard library only).

Entry:  python web/app.py          (run from the repo root)
Listens on $PORT (default 10000). Serves the landing page, system status,
channels, 30-day queue calendar, build jobs, video library / publish, and
settings. No video is ever published automatically: publishing happens only
from /library via an explicit POST with a confirm checkbox, private-first,
and only when the operator is logged in (when a dashboard password is set).

Auth: if YFA_DASHBOARD_PASSWORD is set, / is public and every other route
requires a login (session cookie). If it is NOT set, all routes are open
but every page shows a warning banner: local use only.
"""
import html
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_DIR = os.path.join(ROOT, "web")
JOBS_DIR = os.path.join(WEB_DIR, "jobs")
SCRIPTS = os.path.join(ROOT, "scripts")
REPO_URL = "https://github.com/itsvirgo85-collab/Yt-faceless"
PASSWORD = os.environ.get("YFA_DASHBOARD_PASSWORD") or ""
PORT = int(os.environ.get("PORT") or 10000)

try:
    import yaml
except ImportError:  # pragma: no cover - PyYAML is a declared dependency
    yaml = None

SESSIONS = set()
JOBS = {}          # job_id -> dict(status, channel, keyword, type, package, started, finished, error)
# RLock: build_page() reads the active job while callers may already hold it.
JOBS_LOCK = threading.RLock()
ACTIVE_JOB = {"id": None}


# ---------------------------------------------------------------- helpers
def esc(s):
    return html.escape("" if s is None else str(s))


def load_yaml(path):
    if yaml is None:
        return None
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def minimal_yaml_get(path, *keys):
    """Tiny fallback if PyYAML is unavailable: top-level 'key: value' only."""
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return ""
    section = text
    for key in keys[:-1]:
        m = re.search(r"^%s:\s*$" % re.escape(key), section, re.M)
        if not m:
            return ""
        section = section[m.end():]
        # cut at the next top-level key
        m2 = re.search(r"^[^ #\s][^:]*:", section, re.M)
        if m2:
            section = section[:m2.start()]
    m = re.search(r"^  %s:\s*[\"']?(.*?)[\"']?\s*$" % re.escape(keys[-1]),
                  section, re.M)
    return m.group(1) if m else ""


def channel_info(channel_dir):
    """Return {slug, name, niche, topic, config} or None if no channel.yaml."""
    cfg_path = os.path.join(channel_dir, "channel.yaml")
    if not os.path.isfile(cfg_path):
        return None
    slug = os.path.basename(os.path.abspath(channel_dir))
    cfg = None
    if yaml is not None:
        try:
            cfg = load_yaml(cfg_path) or {}
        except Exception:
            cfg = {}
    ch = (cfg or {}).get("channel") or {}
    name = ch.get("name") or minimal_yaml_get(cfg_path, "channel", "name") or slug
    niche = ch.get("niche") or minimal_yaml_get(cfg_path, "channel", "niche") or ""
    topic = ch.get("topic") or ""
    return {"slug": slug, "name": name, "niche": niche, "topic": topic,
            "config": cfg or {}, "dir": channel_dir}


def list_channels():
    out = []
    base = os.path.join(ROOT, "channels")
    if not os.path.isdir(base):
        return out
    for name in sorted(os.listdir(base)):
        if name.startswith("_"):
            continue
        d = os.path.join(base, name)
        if os.path.isdir(d):
            info = channel_info(d)
            if info:
                out.append(info)
    return out


def get_channel(slug):
    if not slug or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", slug):
        return None
    d = os.path.join(ROOT, "channels", slug)
    if not os.path.isdir(d):
        return None
    return channel_info(d)


def safe_join(root, rel):
    """Join rel under root; return None if it escapes root."""
    p = os.path.abspath(os.path.join(root, rel))
    if os.path.commonpath([p, os.path.abspath(root)]) != os.path.abspath(root):
        return None
    return p


def run_cmd(args, log_fh, timeout=1800):
    """Run a command (cwd=ROOT), streaming stdout+stderr to log_fh.
    Returns the exit code, or -1 on timeout/error."""
    log_fh.write("\n$ %s\n" % " ".join(args))
    log_fh.flush()
    try:
        proc = subprocess.Popen(
            args, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, bufsize=1)
        for line in proc.stdout:
            log_fh.write(line)
            log_fh.flush()
        proc.wait(timeout=timeout)
        log_fh.write("[exit %d]\n" % proc.returncode)
        log_fh.flush()
        return proc.returncode
    except subprocess.TimeoutExpired:
        proc.kill()
        log_fh.write("[TIMEOUT after %ds — killed]\n" % timeout)
        log_fh.flush()
        return -1
    except OSError as exc:
        log_fh.write("[failed to start: %s]\n" % exc)
        log_fh.flush()
        return -1


def ffprobe_duration(path):
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "csv=p=0", path],
            capture_output=True, text=True, timeout=30)
        return float(out.stdout.strip())
    except Exception:
        return None


def fmt_duration(seconds):
    if seconds is None:
        return "unknown"
    seconds = int(round(seconds))
    return "%d:%02d" % (seconds // 60, seconds % 60)


def next_package_number(channel_dir):
    videos = os.path.join(channel_dir, "videos")
    n = 0
    if os.path.isdir(videos):
        for name in os.listdir(videos):
            m = re.fullmatch(r"(\d+)-.*", name)
            if m and os.path.isdir(os.path.join(videos, name)):
                n = max(n, int(m.group(1)))
    return n + 1


# ---------------------------------------------------------------- HTML
CSS = """
body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;
color:#111827;background:#f9fafb}
header{background:#1f2937;color:#fff;padding:14px 20px}
header a{color:#fbbf24;text-decoration:none}
nav{background:#374151;padding:8px 20px}
nav a{color:#e5e7eb;margin-right:16px;text-decoration:none}
nav a:hover{color:#fff;text-decoration:underline}
main{max-width:960px;margin:0 auto;padding:20px}
.banner{background:#fef3c7;border:1px solid #f59e0b;color:#92400e;
padding:10px 14px;border-radius:6px;margin-bottom:16px}
.card{background:#fff;border:1px solid #e5e7eb;border-radius:8px;padding:16px;margin-bottom:16px}
table{border-collapse:collapse;width:100%;background:#fff}
th,td{border:1px solid #e5e7eb;padding:8px 10px;text-align:left;font-size:14px}
th{background:#f3f4f6}
.pill{display:inline-block;padding:2px 10px;border-radius:999px;font-size:12px;font-weight:600}
.pass{background:#dcfce7;color:#166534}.fail{background:#fee2e2;color:#991b1b}
.skip{background:#e5e7eb;color:#374151}.running{background:#dbeafe;color:#1e40af}
pre{background:#111827;color:#e5e7eb;padding:14px;border-radius:8px;overflow:auto;
font-size:13px;white-space:pre-wrap}
code{background:#f3f4f6;padding:1px 5px;border-radius:4px}
input,select{padding:8px;border:1px solid #d1d5db;border-radius:6px;font-size:15px}
button{background:#1f2937;color:#fff;border:0;padding:10px 18px;border-radius:6px;
font-size:15px;cursor:pointer}
button:disabled{background:#9ca3af;cursor:not-allowed}
.danger{background:#b91c1c}
.muted{color:#6b7280;font-size:14px}
img.thumb{width:160px;border-radius:6px;border:1px solid #e5e7eb}
footer{color:#6b7280;font-size:13px;padding:20px;text-align:center}
"""

NAV = [("/", "Home"), ("/status", "Status"), ("/channels", "Channels"),
       ("/queue", "Queue"), ("/build", "Build"), ("/library", "Library"),
       ("/settings", "Settings")]


def page(title, body, active=""):
    banner = ""
    if not PASSWORD:
        banner = ('<div class="banner"><strong>Warning:</strong> No password set '
                  '— local use only. Set YFA_DASHBOARD_PASSWORD before exposing '
                  'this dashboard.</div>')
    nav = "".join(
        '<a href="%s"%s>%s</a>' % (href, ' style="font-weight:700;color:#fff"'
                                  if href == active else "", label)
        for href, label in NAV)
    return ("<!DOCTYPE html><html><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            "<title>%s — Faceless Automation</title><style>%s</style></head><body>"
            "<header><a href='/'>🎬 YouTube Faceless Automation</a></header>"
            "<nav>%s</nav><main>%s%s</main>"
            "<footer>Dashboard only builds and inspects. Publishing is always "
            "explicit, private-first, and per-video approved.</footer>"
            "</body></html>") % (esc(title), CSS, nav, banner, body)


STAGES = [
    ("1 — Keyword", "Find a keyword with verified volume and the lowest competition. No invented numbers."),
    ("2 — Script", "Hook-first script, one scene at a time. Shorts: 5 scenes × ~10 s, 45–60 s total."),
    ("3 — Voice", "Per-scene TTS clips (never one long file) from the voice in channel.yaml."),
    ("4 — Visuals", "Still images / motion backgrounds. No face on screen — hands, food, objects, text cards only."),
    ("5 — Assembly", "ffmpeg build to spec: Short 1080×1920, Long 1920×1080, 30 fps, verified with ffprobe."),
    ("6 — Thumbnail", "Pillow 1280×720, brand colours from channel.yaml, max 3–4 words."),
    ("7 — SEO", "Keyword-first title (≤100 chars), description, 10 tags, playlist, end screens / cards."),
    ("8 — Publish", "API-first (YouTube Data API v3), private-first, only after per-video approval and a copyright check that says “No issues found”."),
    ("9 — Review", "Sunday review: double the winner, cut what underperformed, refresh the queue and calendar."),
]


def home_page():
    rows = "".join("<tr><td><strong>%s</strong></td><td>%s</td></tr>" % (a, b)
                   for a, b in STAGES)
    docs = ["README.md", "SYSTEM.md", "docs/publish-runbook.md",
            "docs/keyword-research.md", "docs/seo-playbook.md",
            "docs/launch-checklist.md", "docs/virality-loop.md",
            "docs/advanced-functions.md"]
    doc_links = "".join(
        '<li><a href="%s/blob/main/%s">%s</a></li>' % (REPO_URL, d, d)
        for d in docs)
    return page("Home", """
<div class="card"><h1>YouTube Faceless Channel Automation</h1>
<p>A standalone, channel-agnostic system for running a faceless YouTube
channel with a repeatable 9-stage pipeline — from keyword research to
publish and weekly review. Voiceover + visuals + text; no face on camera.
One operator produces Shorts and Longs on a fixed weekly cadence, in any
niche: copy <code>channels/_template</code>, fill in <code>channel.yaml</code>,
and the pipeline adapts.</p>
<p><a href="%(repo)s">GitHub repo: itsvirgo85-collab/Yt-faceless</a></p>
<p class="muted">This dashboard builds and inspects videos. It never publishes
on its own — publishing is a separate explicit action from the Library page,
private-first, one video at a time.</p></div>
<div class="card"><h2>How the 9-stage pipeline works</h2>
<table><tr><th>Stage</th><th>What happens</th></tr>%(rows)s</table></div>
<div class="card"><h2>Docs</h2><ul>%(docs)s</ul>
<p>Full operations manual: <a href="%(repo)s/blob/main/SYSTEM.md">SYSTEM.md</a></p></div>
""" % {"repo": REPO_URL, "rows": rows, "docs": doc_links}, active="/")

# ---------------------------------------------------------------- status
def status_page():
    script = os.path.join(ROOT, "standalone", "check_system.py")
    if not os.path.isfile(script):
        return page("Status", """
<div class="card"><h1>System status</h1>
<p><span class="pill skip">NOT AVAILABLE YET</span></p>
<p>The health check <code>standalone/check_system.py</code> is being built
in parallel and is not present in this checkout yet. This page shells out to
<code>python standalone/check_system.py --json</code> and renders its checks
(<code>{"overall": "PASS"|"FAIL", "checks": [{"name", "status", "detail",
"fix"}]}</code>) as soon as the file lands — no placeholder results are
shown in its place.</p></div>
""", active="/status")
    try:
        proc = subprocess.run(
            [sys.executable, "standalone/check_system.py", "--json"],
            cwd=ROOT, capture_output=True, text=True, timeout=120)
        data = json.loads(proc.stdout)
    except subprocess.TimeoutExpired:
        return page("Status", '<div class="card"><h1>System status</h1>'
                    '<p><span class="pill fail">ERROR</span> Health check timed '
                    'out after 120 s.</p></div>', active="/status")
    except (ValueError, OSError) as exc:
        return page("Status", '<div class="card"><h1>System status</h1>'
                    '<p><span class="pill fail">ERROR</span> Could not parse '
                    'health-check output: %s</p><pre>%s</pre></div>'
                    % (esc(exc), esc(getattr(proc, "stdout", "")[:2000])),
                    active="/status")
    overall = str(data.get("overall", "UNKNOWN")).upper()
    pill = "pass" if overall == "PASS" else "fail"
    rows = ""
    for c in data.get("checks", []):
        st = str(c.get("status", "")).upper()
        cls = {"PASS": "pass", "FAIL": "fail"}.get(st, "skip")
        fix = c.get("fix") or ""
        rows += ("<tr><td>%s</td><td><span class='pill %s'>%s</span></td>"
                 "<td>%s</td><td>%s</td></tr>") % (
                     esc(c.get("name", "")), cls, esc(st),
                     esc(c.get("detail", "")),
                     ("<strong>Fix:</strong> " + esc(fix)) if st == "FAIL" and fix else "")
    return page("Status", """
<div class="card"><h1>System status</h1>
<p>Overall: <span class="pill %(pill)s">%(overall)s</span></p>
<p class="muted">From <code>python standalone/check_system.py --json</code>,
run live on this page load.</p></div>
<div class="card"><table><tr><th>Check</th><th>Status</th><th>Detail</th>
<th>Fix (on FAIL)</th></tr>%(rows)s</table></div>
""" % {"pill": pill, "overall": esc(overall), "rows": rows}, active="/status")


# ---------------------------------------------------------------- channels
def channels_page():
    chans = list_channels()
    if not chans:
        body = "<div class='card'><h1>Channels</h1><p>No channels found under <code>channels/</code>.</p></div>"
    else:
        rows = "".join(
            "<tr><td><strong>%s</strong></td><td>%s</td><td>%s</td>"
            "<td><a href='/queue?channel=%s'>Queue</a> · "
            "<a href='/build?channel=%s'>Build</a> · "
            "<a href='/settings'>Settings</a></td></tr>" % (
                esc(c["name"]), esc(c["slug"]), esc(c["niche"]),
                esc(c["slug"]), esc(c["slug"]))
            for c in chans)
        body = ("<div class='card'><h1>Channels</h1><p class='muted'>%d channel(s). "
                "Configs live in <code>channels/&lt;slug&gt;/channel.yaml</code>; "
                "no credential values are shown anywhere on this dashboard.</p>"
                "<table><tr><th>Name</th><th>Slug</th><th>Niche</th><th></th></tr>%s</table></div>"
                % (len(chans), rows))
    return page("Channels", body, active="/channels")


# ---------------------------------------------------------------- queue
def queue_page(channel_slug):
    chans = list_channels()
    if not chans:
        return page("Queue", "<div class='card'><h1>Queue</h1><p>No channels found.</p></div>",
                    active="/queue")
    chan = get_channel(channel_slug) if channel_slug else chans[0]
    if chan is None:
        chan = chans[0]
    options = "".join(
        '<option value="%s"%s>%s (%s)</option>' % (
            esc(c["slug"]), " selected" if c["slug"] == chan["slug"] else "",
            esc(c["name"]), esc(c["slug"])) for c in chans)
    cal_path = os.path.join(ROOT, "channels", chan["slug"], "calendar.md")
    error = ""
    try:
        proc = subprocess.run(
            [sys.executable, "scripts/calendar_plan.py", "--channel",
             os.path.join("channels", chan["slug"]), "--days", "30"],
            cwd=ROOT, capture_output=True, text=True, timeout=60)
        if proc.returncode != 0:
            error = proc.stdout + proc.stderr
    except (OSError, subprocess.TimeoutExpired) as exc:
        error = str(exc)
    rows = ""
    if os.path.isfile(cal_path):
        in_table = False
        with open(cal_path, encoding="utf-8") as fh:
            for line in fh:
                line = line.rstrip("\n")
                if line.startswith("| Date |"):
                    in_table = True
                    continue
                if in_table:
                    if not line.startswith("|"):
                        break
                    if set(line.replace("|", "").replace("-", "").strip()) == set():
                        continue
                    cells = [c.strip() for c in line.strip().strip("|").split("|")]
                    if len(cells) >= 6:
                        rows += "<tr>%s</tr>" % "".join(
                            "<td>%s</td>" % esc(c) for c in cells[:6])
    body = ('<div class="card"><h1>30-day queue — %s</h1>'
            '<form method="get" action="/queue"><label>Channel: '
            '<select name="channel">%s</select></label> '
            '<button type="submit">Show</button></form>'
            '<p class="muted">Generated live by '
            '<code>scripts/calendar_plan.py --channel channels/%s --days 30</code> '
            '(Longs Mon+Thu, Shorts Wed/Fri/Sat; Tue production, Sun review). '
            'Status comes from <code>queue.json</code> / <code>published.json</code>.</p></div>'
            % (esc(chan["name"]), options, esc(chan["slug"])))
    if error:
        body += ('<div class="card"><p><span class="pill fail">ERROR</span> '
                 'Calendar script failed:</p><pre>%s</pre></div>' % esc(error[-2000:]))
    elif rows:
        body += ('<div class="card"><table><tr><th>Date</th><th>Weekday</th>'
                 '<th>Type</th><th>Keyword</th><th>Title</th><th>Status</th></tr>'
                 '%s</table></div>' % rows)
    else:
        body += '<div class="card"><p>No calendar rows found.</p></div>'
    return page("Queue", body, active="/queue")


# ---------------------------------------------------------------- build jobs
def job_status(job_id):
    with JOBS_LOCK:
        job = dict(JOBS.get(job_id, {}))
    sidecar = os.path.join(JOBS_DIR, job_id + ".json")
    if not job and os.path.isfile(sidecar):
        try:
            with open(sidecar, encoding="utf-8") as fh:
                job = json.load(fh)
        except (ValueError, OSError):
            job = {}
    return job


def save_job(job_id, job):
    with JOBS_LOCK:
        JOBS[job_id] = dict(job)
    try:
        with open(os.path.join(JOBS_DIR, job_id + ".json"), "w",
                  encoding="utf-8") as fh:
            json.dump(job, fh, indent=2)
    except OSError:
        pass


def run_build_job(job_id, slug, vtype, keyword, title):
    job = job_status(job_id)
    log_path = os.path.join(JOBS_DIR, job_id + ".log")
    channel_dir = os.path.join("channels", slug)
    number = next_package_number(os.path.join(ROOT, channel_dir))
    pkg_name = "%03d-%s" % (number, slug)
    pkg_rel = os.path.join(channel_dir, "videos", pkg_name)
    job.update({"package": pkg_rel, "status": "running"})
    save_job(job_id, job)
    try:
        with open(log_path, "a", encoding="utf-8") as log:
            log.write("Build job %s — channel=%s type=%s keyword=%r title=%r\n"
                      % (job_id, slug, vtype, keyword, title))
            log.write("Package: %s (next free number %d)\n" % (pkg_rel, number))
            # Step 1 is run with captured output: new_video.py names the
            # package from the slugified channel HANDLE (e.g. 006-democooking),
            # which need not equal the channel slug (demo-cooking). Parse the
            # real directory from its "Created package:" line so the later
            # steps point at the directory that actually exists.
            log.write("\n=== 1/5 new_video (scaffold package) ===\n")
            log.flush()
            proc = subprocess.run(
                [sys.executable, "scripts/new_video.py", "--channel",
                 channel_dir, "--type", vtype, "--keyword", keyword,
                 "--title", title, "--number", str(number)],
                cwd=ROOT, capture_output=True, text=True, timeout=300)
            log.write("$ python3 scripts/new_video.py --channel %s --type %s "
                      "--keyword %r --title %r --number %d\n"
                      % (channel_dir, vtype, keyword, title, number))
            log.write(proc.stdout)
            log.write(proc.stderr)
            log.write("[exit %d]\n" % proc.returncode)
            log.flush()
            if proc.returncode != 0:
                job["status"] = "failed"
                job["error"] = "1/5 new_video failed (exit %d) — stopped here." % proc.returncode
                job["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
                save_job(job_id, job)
                return
            m = re.search(r"Created package:\s*(.+?)\s*$", proc.stdout, re.M)
            if m:
                created_abs = m.group(1).strip()
                pkg_rel = os.path.relpath(created_abs, ROOT)
                job["package"] = pkg_rel
                save_job(job_id, job)
                log.write("Package dir (from new_video.py): %s\n" % pkg_rel)
            steps = [
                ("2/5 make_voice (TTS per scene)", [sys.executable,
                 "scripts/make_voice.py", "--channel", channel_dir,
                 "--video", pkg_rel]),
                ("3/5 build_%s (ffmpeg assembly)" % vtype, [sys.executable,
                 "scripts/build_%s.py" % vtype, "--channel", channel_dir,
                 "--video", pkg_rel]),
                ("4/5 build_thumbnail", [sys.executable,
                 "scripts/build_thumbnail.py", "--channel", channel_dir,
                 "--video", pkg_rel, "--headline", title[:60],
                 "--subline", (job.get("channel_name") or slug)]),
                ("5/5 quality_gates", [sys.executable,
                 "scripts/quality_gates.py", "--channel", channel_dir,
                 "--video", pkg_rel, "--type", vtype]),
            ]
            failed = None
            for label, cmd in steps:
                log.write("\n=== %s ===\n" % label)
                log.flush()
                rc = run_cmd(cmd, log)
                if rc != 0:
                    failed = "%s failed (exit %d) — stopped here." % (label, rc)
                    log.write("STOPPED: %s\n" % failed)
                    break
            job["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
            if failed:
                job["status"] = "failed"
                job["error"] = failed
            else:
                job["status"] = "done"
                log.write("\nBUILD COMPLETE: %s\n" % pkg_rel)
                log.write("Next: review video.mp4 + thumbnail.jpg, then "
                          "publish from the Library page (explicit, private-first).\n")
    except Exception as exc:  # never leave a job stuck in "running"
        job["status"] = "failed"
        job["error"] = "job runner error: %s" % exc
        job["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
        try:
            with open(log_path, "a", encoding="utf-8") as log:
                log.write("\nJOB RUNNER ERROR: %s\n" % exc)
        except OSError:
            pass
    finally:
        save_job(job_id, job)
        with JOBS_LOCK:
            if ACTIVE_JOB.get("id") == job_id:
                ACTIVE_JOB["id"] = None


def build_page(channel_slug="", message="", error=False):
    chans = list_channels()
    options = "".join(
        '<option value="%s"%s>%s (%s)</option>' % (
            esc(c["slug"]), " selected" if c["slug"] == channel_slug else "",
            esc(c["name"]), esc(c["slug"])) for c in chans)
    with JOBS_LOCK:
        active = ACTIVE_JOB.get("id")
    notice = ""
    if message:
        notice = ('<div class="card"><p><span class="pill %s">%s</span> %s</p></div>'
                  % ("fail" if error else "pass", "ERROR" if error else "OK",
                     esc(message)))
    active_note = ""
    if active:
        active_note = ('<div class="card"><p>A build is currently running: '
                       '<a href="/jobs/%s">job %s</a>. Starting another build '
                       'is blocked until it finishes.</p></div>'
                       % (esc(active), esc(active)))
    # recent jobs
    recent = ""
    try:
        files = sorted((f for f in os.listdir(JOBS_DIR) if f.endswith(".json")),
                       reverse=True)[:5]
        items = []
        for f in files:
            jid = f[:-5]
            j = job_status(jid)
            if j:
                items.append('<li><a href="/jobs/%s">%s</a> — %s · %s · %s — '
                             '<strong>%s</strong></li>' % (
                                 esc(jid), esc(jid), esc(j.get("channel", "")),
                                 esc(j.get("type", "")), esc(j.get("keyword", "")),
                                 esc(j.get("status", ""))))
        if items:
            recent = '<div class="card"><h2>Recent jobs</h2><ul>%s</ul></div>' % "".join(items)
    except OSError:
        pass
    return page("Build", """
%(notice)s%(active)s
<div class="card"><h1>Build a video</h1>
<p class="muted">Runs the pipeline in order — new_video → make_voice →
build → thumbnail → quality gates — stopping on the first failure.
It does <strong>not</strong> publish. Scene images are a Stage 4 input:
the scaffolded package needs its <code>images/sceneN.webp</code> files
before the build step can succeed; add them to the package first, or the
job will stop at the build step and the log will say which files are missing.
The title is derived from the keyword (title-cased).</p>
<form method="post" action="/build">
<label>Channel:<br><select name="channel">%(options)s</select></label><br><br>
<label>Keyword:<br><input name="keyword" size="50" required
placeholder="e.g. easy meals for one person"></label><br><br>
<label>Type:</label>
<label><input type="radio" name="type" value="short" checked> Short</label>
<label><input type="radio" name="type" value="long"> Long</label><br><br>
<button type="submit">Start build</button></form></div>
%(recent)s
""" % {"notice": notice, "active": active_note, "options": options,
       "recent": recent}, active="/build")


def job_page(job_id):
    job = job_status(job_id)
    if not job:
        return page("Job", '<div class="card"><h1>Job not found</h1>'
                    '<p>No job with id <code>%s</code>.</p></div>' % esc(job_id),
                    active="/build"), 404
    log_path = os.path.join(JOBS_DIR, job_id + ".log")
    log_text = ""
    if os.path.isfile(log_path):
        with open(log_path, encoding="utf-8") as fh:
            log_text = fh.read()
    status = job.get("status", "unknown")
    pill = {"running": "running", "done": "pass", "failed": "fail"}.get(status, "skip")
    refresh = ('<meta http-equiv="refresh" content="3">' if status == "running" else "")
    err = ('<p><strong>Failed:</strong> %s</p>' % esc(job["error"])) if job.get("error") else ""
    done_note = ""
    if status == "done" and job.get("package"):
        done_note = ('<p>Package built: <code>%s</code> — review it, then '
                     'publish from the <a href="/library">Library</a>.</p>'
                     % esc(job["package"]))
    body = ('<div class="card"><h1>Job %s</h1>'
            '<p>Status: <span class="pill %s">%s</span> &nbsp; Channel: %s &nbsp; '
            'Type: %s &nbsp; Keyword: %s<br>Started: %s%s</p>%s%s'
            '<p class="muted">%s</p></div>'
            '<div class="card"><h2>Log</h2><pre>%s</pre>'
            '<p><a href="/jobs/%s/log">Raw log</a></p></div>'
            % (esc(job_id), pill, esc(status.upper()), esc(job.get("channel", "")),
               esc(job.get("type", "")), esc(job.get("keyword", "")),
               esc(job.get("started", "")),
               (" &nbsp; Finished: " + esc(job["finished"])) if job.get("finished") else "",
               err, done_note,
               "Live — this page refreshes every 3 s while the job runs."
               if status == "running" else "", esc(log_text), esc(job_id)))
    html_doc = page("Job " + job_id, body, active="/build")
    if refresh:
        html_doc = html_doc.replace("<head>", "<head>" + refresh, 1)
    return html_doc, 200

# ---------------------------------------------------------------- library
def parse_upload_sheet(path):
    """Extract title / description / tags from an upload-sheet.md.
    Returns dict; missing sections come back empty."""
    out = {"title": "", "description": "", "tags": ""}
    if not os.path.isfile(path):
        return out
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    sections = {}
    current = None
    for line in text.splitlines():
        m = re.match(r"##\s+(.+?)\s*$", line)
        if m:
            current = m.group(1).strip().lower()
            sections[current] = []
        elif current is not None:
            sections[current].append(line)
    def grab(*names):
        for n in names:
            if n in sections:
                lines = [l for l in sections[n]
                         if l.strip() and not l.strip().startswith(">")]
                return "\n".join(lines).strip()
        return ""
    out["title"] = grab("title").splitlines()[0].strip() if grab("title") else ""
    out["description"] = grab("description")
    out["tags"] = grab("tags").replace("\n", " ").strip()
    return out


def list_videos():
    videos = []
    base = os.path.join(ROOT, "channels")
    if not os.path.isdir(base):
        return videos
    for slug in sorted(os.listdir(base)):
        if slug.startswith("_"):
            continue
        vdir = os.path.join(base, slug, "videos")
        if not os.path.isdir(vdir):
            continue
        chan = channel_info(os.path.join(base, slug))
        for pkg in sorted(os.listdir(vdir)):
            pdir = os.path.join(vdir, pkg)
            mp4 = os.path.join(pdir, "video.mp4")
            if not (os.path.isdir(pdir) and os.path.isfile(mp4)):
                continue
            sheet = parse_upload_sheet(os.path.join(pdir, "upload-sheet.md"))
            kw = ""
            scenes = os.path.join(pdir, "scenes.yaml")
            if os.path.isfile(scenes):
                try:
                    meta = load_yaml(scenes) or {}
                    kw = str(meta.get("keyword") or meta.get("title") or "")
                except Exception:
                    kw = ""
            if not kw:
                kw = sheet["title"] or pkg
            thumb = None
            for name in ("thumbnail.jpg", "thumbnail-a.jpg"):
                if os.path.isfile(os.path.join(pdir, name)):
                    thumb = "channels/%s/videos/%s/%s" % (slug, pkg, name)
                    break
            videos.append({
                "channel": slug, "channel_name": (chan or {}).get("name", slug),
                "package": pkg, "pkg_rel": "channels/%s/videos/%s" % (slug, pkg),
                "title": sheet["title"] or kw, "keyword": kw,
                "duration": ffprobe_duration(mp4),
                "size": os.path.getsize(mp4),
                "thumb": thumb,
                "sheet_rel": "channels/%s/videos/%s/upload-sheet.md" % (slug, pkg),
            })
    return videos


def library_page(message="", error=False):
    videos = list_videos()
    notice = ""
    if message:
        notice = ('<div class="card"><p><span class="pill %s">%s</span> %s</p></div>'
                  % ("fail" if error else "pass", "ERROR" if error else "OK",
                     esc(message)))
    if not videos:
        body = notice + ("<div class='card'><h1>Library</h1>"
                         "<p>No finished videos found (<code>channels/*/videos/*/video.mp4</code>).</p></div>")
        return page("Library", body, active="/library")
    cards = ""
    for v in videos:
        thumb = ('<img class="thumb" src="/media?path=%s" alt="thumbnail">'
                 % urllib.parse.quote(v["thumb"])) if v["thumb"] else "<p class='muted'>No thumbnail yet.</p>"
        cards += """
<div class="card"><h2>%(title)s</h2>
<p class="muted">%(channel_name)s · %(package)s · keyword: %(keyword)s</p>
%(thumb)s
<p>Duration: %(dur)s · Size: %(size_mb).1f MB</p>
<p><a href="/sheet?path=%(sheet)s">Upload sheet</a></p>
<form method="post" action="/publish" onsubmit="return confirm('Publish %(title_esc)s as PRIVATE via the YouTube API? Nothing goes public from this step.');">
<input type="hidden" name="channel" value="%(channel)s">
<input type="hidden" name="package" value="%(package)s">
<label><input type="checkbox" name="confirm" value="yes" required>
I approve publishing THIS video (private-first). I have reviewed the video,
thumbnail and upload sheet.</label><br><br>
<button type="submit">Publish (private-first)</button></form></div>
""" % {"title": esc(v["title"]), "channel_name": esc(v["channel_name"]),
       "package": esc(v["package"]), "keyword": esc(v["keyword"]),
       "thumb": thumb, "dur": esc(fmt_duration(v["duration"])),
       "size_mb": v["size"] / 1048576,
       "sheet": urllib.parse.quote(v["sheet_rel"]),
       "title_esc": esc(v["title"]).replace("'", "&#39;"),
       "channel": esc(v["channel"]), "package": esc(v["package"])}
    return page("Library", notice +
                "<div class='card'><h1>Library</h1><p class='muted'>%d finished "
                "video(s). Publishing is explicit and private-first — the "
                "confirm checkbox plus this button are the approval for that "
                "one video only. Copyright must say “No issues found” before "
                "anything goes public (see docs/publish-runbook.md).</p></div>%s"
                % (len(videos), cards), active="/library")


# ---------------------------------------------------------------- publish
PUBLISH_SETUP_GUIDE = """
<ol>
<li>Google Cloud project → enable <strong>YouTube Data API v3</strong> (+ YouTube Analytics API for stats).</li>
<li>OAuth consent screen → User type <strong>External</strong> → add the channel owner's Google account as a test user.</li>
<li>Credentials → Create OAuth client ID → <strong>Desktop app</strong> → download <code>client_secret.json</code> into the channel directory (never commit it).</li>
<li>One browser consent run → <code>token.json</code> saved in the channel directory (auto-refreshes; one token file per channel).</li>
<li>Set the OAuth app publishing status to <strong>“In production”</strong> — apps left in “Testing” get refresh tokens that expire after 7 days.</li>
<li>Verify: <code>python3 scripts/publish_api.py --channel channels/&lt;slug&gt; --check-setup</code></li>
</ol>
<p>Full runbook: <a href="%s/blob/main/docs/publish-runbook.md">docs/publish-runbook.md</a>.
Caveats: some brand-new Cloud projects start at 0 quota — check Cloud Console → APIs &amp; Services → YouTube Data API v3 → Quotas first. Quota is per project, not per channel; it resets at midnight Pacific Time.</p>
""" % REPO_URL


def channel_credentials(chan):
    """Return (client_secret_present, token_present, secret_path, token_path)."""
    cfg = chan.get("config") or {}
    api = cfg.get("youtube_api") or {}
    secret = api.get("client_secrets_file") or "client_secret.json"
    token = api.get("token_file") or "token.json"
    s_path = secret if os.path.isabs(secret) else os.path.join(chan["dir"], secret)
    t_path = token if os.path.isabs(token) else os.path.join(chan["dir"], token)
    return os.path.isfile(s_path), os.path.isfile(t_path), s_path, t_path


def publish_video(chan, pkg):
    """Run the publish chain for one approved video. Returns (ok, html_body)."""
    secret_ok, token_ok, _, _ = channel_credentials(chan)
    channel_dir = os.path.join("channels", chan["slug"])
    pkg_rel = os.path.join(channel_dir, "videos", pkg)
    pkg_abs = os.path.join(ROOT, pkg_rel)
    mp4 = os.path.join(pkg_abs, "video.mp4")
    if not os.path.isfile(mp4):
        return False, "Video file not found: %s" % esc(pkg_rel + "/video.mp4")
    if not (secret_ok and token_ok):
        missing = []
        if not secret_ok:
            missing.append("client_secret.json")
        if not token_ok:
            missing.append("token.json")
        body = ('<div class="card"><h1>Publish — setup needed</h1>'
                '<p><span class="pill fail">NOT READY</span> Missing in '
                '<code>channels/%s/</code>: <strong>%s</strong>. Nothing was '
                'uploaded.</p>%s</div>' % (
                    esc(chan["slug"]), esc(", ".join(missing)), PUBLISH_SETUP_GUIDE))
        return False, body
    sheet = parse_upload_sheet(os.path.join(pkg_abs, "upload-sheet.md"))
    if not sheet["title"]:
        return False, "Upload sheet has no title — review the package before publishing."
    thumb = os.path.join(pkg_abs, "thumbnail.jpg")
    args_base = [sys.executable, "scripts/publish_api.py", "--channel", channel_dir,
                 "--video", os.path.join(pkg_rel, "video.mp4"),
                 "--title", sheet["title"], "--privacy", "private"]
    if sheet["description"]:
        args_base += ["--description", sheet["description"]]
    if sheet["tags"]:
        args_base += ["--tags", sheet["tags"]]
    if os.path.isfile(thumb):
        args_base += ["--thumbnail", os.path.join(pkg_rel, "thumbnail.jpg")]
    captions = os.path.join(pkg_abs, "captions.srt")
    if os.path.isfile(captions):
        args_base += ["--captions", os.path.join(pkg_rel, "captions.srt")]
    out = []
    for label, args in (("check-setup", [sys.executable, "scripts/publish_api.py",
                                         "--channel", channel_dir, "--check-setup"]),
                        ("dry-run", args_base + ["--dry-run"]),
                        ("live upload (private)", args_base)):
        proc = subprocess.run(args, cwd=ROOT, capture_output=True, text=True,
                              timeout=900)
        out.append("=== %s (exit %d) ===\n%s\n%s" % (
            label, proc.returncode, proc.stdout, proc.stderr))
        if proc.returncode != 0:
            body = ('<div class="card"><h1>Publish stopped at %s</h1>'
                    '<p><span class="pill fail">FAILED</span> Nothing was '
                    'made public. Fix the problem below and retry.</p>'
                    '<pre>%s</pre><p><a href="/library">Back to Library</a></p></div>'
                    % (esc(label), esc("\n".join(out)[-4000:])))
            return False, body
    body = ('<div class="card"><h1>Published (private)</h1>'
            '<p><span class="pill pass">UPLOADED PRIVATE</span> <strong>%s</strong> '
            'was uploaded as <strong>private</strong>. Nothing is public yet.</p>'
            '<p>Next, per docs/publish-runbook.md: wait for the YouTube checks, '
            'confirm the copyright result says <strong>“No issues found”</strong>, '
            'and only then flip it public with '
            '<code>python3 scripts/publish_api.py --channel %s '
            '--update-video &lt;VIDEO_ID&gt; --privacy public</code>.</p>'
            '<pre>%s</pre><p><a href="/library">Back to Library</a></p></div>'
            % (esc(sheet["title"]), esc(channel_dir), esc("\n".join(out)[-4000:])))
    return True, body


# ---------------------------------------------------------------- settings
def settings_page():
    chans = list_channels()
    rows = ""
    for c in chans:
        s_ok, t_ok, _, _ = channel_credentials(c)
        voice = ((c.get("config") or {}).get("voice") or {})
        rows += ("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
                 % (esc(c["name"]),
                    "✅ present" if s_ok else "❌ missing",
                    "✅ present" if t_ok else "❌ missing",
                    esc(str(voice.get("id", ""))),
                    esc(str(voice.get("language", "")))))
    try:
        ff = subprocess.run(["ffmpeg", "-version"], capture_output=True,
                            text=True, timeout=10).stdout.splitlines()[0]
    except Exception:
        ff = "ffmpeg not found"
    tts_path = shutil.which("tts") or "/opt/hatch/bin/tts"
    tts_ok = os.path.isfile(tts_path) or shutil.which("tts") is not None
    try:
        import PIL
        pil_v = PIL.__version__
    except Exception:
        pil_v = "not installed"
    yaml_v = getattr(yaml, "__version__", "not installed") if yaml else "not installed"
    body = """
<div class="card"><h1>Settings — what is set (values never shown)</h1>
<p class="muted">This page reports only <em>whether</em> a credential is present,
never its value. Add missing files on the machine that runs the dashboard
(or in the Render dashboard, as env vars / secret files) — never commit them.</p>
<table><tr><th>Channel</th><th>client_secret.json</th><th>token.json</th>
<th>TTS voice id</th><th>Voice language</th></tr>%(rows)s</table></div>
<div class="card"><h2>Environment</h2><table>
<tr><th>Setting</th><th>Value / status</th></tr>
<tr><td>PEXELS_API_KEY (B-roll)</td><td>%(pexels)s</td></tr>
<tr><td>TTS engine</td><td>%(tts)s</td></tr>
<tr><td>ffmpeg</td><td>%(ff)s</td></tr>
<tr><td>Python</td><td>%(py)s</td></tr>
<tr><td>PyYAML / Pillow</td><td>%(yaml)s / %(pil)s</td></tr>
<tr><td>Dashboard password</td><td>%(pw)s</td></tr>
</table></div>
<div class="card"><h2>How to set each</h2><ul>
<li><strong>YouTube API</strong> (<code>client_secret.json</code> + <code>token.json</code>,
per channel): one-time setup in <a href="%(repo)s/blob/main/docs/publish-runbook.md">docs/publish-runbook.md §1</a>
— Cloud project, Desktop-app OAuth client, one browser consent run. Then verify with
<code>python3 scripts/publish_api.py --channel channels/&lt;slug&gt; --check-setup</code>.</li>
<li><strong>PEXELS_API_KEY</strong>: set as an environment variable where the dashboard runs
(<code>export PEXELS_API_KEY=…</code> locally, or an env var in Render). Used by
<code>scripts/broll_pexels.py</code> for B-roll; the dashboard only reports set / not set.</li>
<li><strong>TTS voice</strong>: per channel in <code>channel.yaml → voice.id / voice.speed /
voice.language</code>; the voice step calls the <code>tts</code> CLI once per scene.</li>
<li><strong>Dashboard password</strong>: set <code>YFA_DASHBOARD_PASSWORD</code> before
exposing this dashboard; without it every page shows the local-use-only warning.</li>
</ul></div>
""" % {"rows": rows or "<tr><td colspan='5'>No channels found.</td></tr>",
       "pexels": "✅ set" if os.environ.get("PEXELS_API_KEY") else "❌ not set",
       "tts": ("<code>%s</code> — found" % esc(tts_path)) if tts_ok
              else "❌ <code>tts</code> CLI not found",
       "ff": esc(ff), "py": esc(sys.version.split()[0]),
       "yaml": esc(yaml_v), "pil": esc(pil_v),
       "pw": "✅ set (login required)" if PASSWORD else "❌ not set — local use only",
       "repo": REPO_URL}
    return page("Settings", body, active="/settings")


# ---------------------------------------------------------------- login
def login_page(error=""):
    msg = ('<p><span class="pill fail">LOGIN FAILED</span> Wrong password.</p>'
           if error else "")
    return page("Login", """
<div class="card"><h1>Log in</h1>%s
<p class="muted">This dashboard is password-protected
(<code>YFA_DASHBOARD_PASSWORD</code>). The home page stays public.</p>
<form method="post" action="/login">
<label>Password:<br><input type="password" name="password" required></label><br><br>
<button type="submit">Log in</button></form></div>
""" % msg, active="")

# ---------------------------------------------------------------- HTTP layer
PUBLIC_PATHS = ("/", "/login")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # keep stdout quiet
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    # -- plumbing
    def _send(self, body, status=200, content_type="text/html; charset=utf-8",
              extra_headers=None):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        for k, v in (extra_headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _redirect(self, where, cookie=None):
        headers = {"Location": where}
        if cookie:
            headers["Set-Cookie"] = cookie
        self._send("", status=303, extra_headers=headers)

    def _authed(self):
        if not PASSWORD:
            return True
        cookie = self.headers.get("Cookie") or ""
        for part in cookie.split(";"):
            part = part.strip()
            if part.startswith("yfa_session="):
                if part.split("=", 1)[1].strip() in SESSIONS:
                    return True
        return False

    def _require_auth(self):
        if self._authed():
            return True
        self._redirect("/login")
        return False

    def _read_form(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("utf-8", "replace") if length else ""
        return {k: v[0] for k, v in
                urllib.parse.parse_qs(raw).items() if v}

    # -- routes
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path, qs = parsed.path, urllib.parse.parse_qs(parsed.query)
        if path == "/":
            return self._send(home_page())
        if path == "/login":
            return self._send(login_page())
        if path == "/logout":
            cookie = self.headers.get("Cookie") or ""
            for part in cookie.split(";"):
                part = part.strip()
                if part.startswith("yfa_session="):
                    SESSIONS.discard(part.split("=", 1)[1].strip())
            return self._redirect("/", cookie="yfa_session=; Path=/; Max-Age=0")
        if not self._require_auth():
            return
        if path == "/status":
            return self._send(status_page())
        if path == "/channels":
            return self._send(channels_page())
        if path == "/queue":
            return self._send(queue_page((qs.get("channel") or [""])[0]))
        if path == "/build":
            return self._send(build_page((qs.get("channel") or [""])[0]))
        if path == "/library":
            return self._send(library_page())
        if path == "/settings":
            return self._send(settings_page())
        if path.startswith("/jobs/") and path.endswith("/log"):
            job_id = path[len("/jobs/"):-len("/log")]
            log_path = os.path.join(JOBS_DIR, job_id + ".log")
            if not os.path.isfile(log_path):
                return self._send("No log for job %s" % esc(job_id), status=404,
                                  content_type="text/plain; charset=utf-8")
            with open(log_path, "rb") as fh:
                return self._send(fh.read(), content_type="text/plain; charset=utf-8")
        if path.startswith("/jobs/"):
            job_id = path[len("/jobs/"):]
            if not re.fullmatch(r"[A-Za-z0-9_-]+", job_id or ""):
                return self._send("Bad job id", status=400)
            body, status = job_page(job_id)
            return self._send(body, status=status)
        if path == "/media":
            rel = (qs.get("path") or [""])[0]
            full = safe_join(ROOT, rel)
            if (not full or not os.path.isfile(full)
                    or not full.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))):
                return self._send("Not found", status=404)
            with open(full, "rb") as fh:
                data = fh.read()
            ctype = ("image/jpeg" if full.lower().endswith((".jpg", ".jpeg"))
                     else "image/png" if full.lower().endswith(".png")
                     else "image/webp")
            return self._send(data, content_type=ctype)
        if path == "/sheet":
            rel = (qs.get("path") or [""])[0]
            full = safe_join(ROOT, rel)
            if (not full or not os.path.isfile(full)
                    or not full.endswith(".md")):
                return self._send("Not found", status=404)
            with open(full, encoding="utf-8") as fh:
                text = fh.read()
            return self._send(page("Upload sheet",
                                   '<div class="card"><h1>Upload sheet</h1>'
                                   '<p class="muted">%s</p><pre>%s</pre>'
                                   '<p><a href="/library">Back to Library</a></p></div>'
                                   % (esc(rel), esc(text)), active="/library"))
        return self._send(page("Not found",
                               "<div class='card'><h1>404</h1><p>No such page: "
                               "<code>%s</code></p></div>" % esc(path)),
                          status=404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        if path == "/login":
            form = self._read_form()
            if PASSWORD and form.get("password") == PASSWORD:
                token = secrets.token_hex(32)
                SESSIONS.add(token)
                return self._redirect("/status", cookie=(
                    "yfa_session=%s; Path=/; HttpOnly; SameSite=Lax" % token))
            if not PASSWORD:
                return self._send(login_page("nopassword"), status=400)
            return self._send(login_page("bad"), status=401)
        if not self._require_auth():
            return
        if path == "/build":
            form = self._read_form()
            slug = (form.get("channel") or "").strip()
            keyword = (form.get("keyword") or "").strip()
            vtype = (form.get("type") or "short").strip()
            chan = get_channel(slug)
            if chan is None:
                return self._send(build_page(message="Unknown channel: %s" % slug,
                                             error=True), status=400)
            if vtype not in ("short", "long"):
                return self._send(build_page(message="Type must be Short or Long.",
                                             error=True), status=400)
            if not keyword or len(keyword) > 120:
                return self._send(build_page(message="Keyword is required (max 120 chars).",
                                             error=True), status=400)
            with JOBS_LOCK:
                active_id = ACTIVE_JOB.get("id")
            if active_id is not None:
                # NOTE: render the 409 page OUTSIDE the lock — build_page()
                # reads the active job itself, so rendering inside the lock
                # would deadlock a non-reentrant lock.
                return self._send(build_page(
                    message="A build is already running (job %s). "
                            "Wait for it to finish before starting another."
                            % active_id, error=True), status=409)
            with JOBS_LOCK:
                job_id = "%s-%s" % (time.strftime("%Y%m%d-%H%M%S"),
                                    secrets.token_hex(3))
                ACTIVE_JOB["id"] = job_id
            title = keyword.title()
            job = {"id": job_id, "channel": slug, "channel_name": chan["name"],
                   "keyword": keyword, "type": vtype, "title": title,
                   "status": "running",
                   "started": time.strftime("%Y-%m-%d %H:%M:%S")}
            save_job(job_id, job)
            open(os.path.join(JOBS_DIR, job_id + ".log"), "w").close()
            t = threading.Thread(target=run_build_job,
                                 args=(job_id, slug, vtype, keyword, title),
                                 daemon=True)
            t.start()
            return self._redirect("/jobs/" + job_id)
        if path == "/publish":
            form = self._read_form()
            slug = (form.get("channel") or "").strip()
            pkg = (form.get("package") or "").strip()
            chan = get_channel(slug)
            if chan is None or not re.fullmatch(r"\d+-[A-Za-z0-9-]+", pkg or ""):
                return self._send(library_page(
                    message="Unknown channel or video package.", error=True),
                    status=400)
            if form.get("confirm") != "yes":
                return self._send(library_page(
                    message="Publish needs the confirm checkbox — approval is "
                            "per video, and the checkbox is that approval.",
                    error=True), status=400)
            ok, body = publish_video(chan, pkg)
            return self._send(page("Publish", body, active="/library"),
                              status=200 if ok else 400)
        return self._send("Not found", status=404)


def main():
    os.makedirs(JOBS_DIR, exist_ok=True)
    # A job left "running" in its sidecar died with a previous server
    # process (or was stuck behind a lock); never present it as running.
    for name in os.listdir(JOBS_DIR):
        if not name.endswith(".json"):
            continue
        path = os.path.join(JOBS_DIR, name)
        try:
            with open(path, encoding="utf-8") as fh:
                job = json.load(fh)
            if job.get("status") == "running":
                job["status"] = "failed"
                job["error"] = ("server restarted while this job was running; "
                                "see the log for how far it got")
                job["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(job, fh, indent=2)
        except (ValueError, OSError):
            pass
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print("Faceless automation dashboard on http://0.0.0.0:%d" % PORT)
    print("Password protection: %s" % ("ON" if PASSWORD else
          "OFF — local use only (set YFA_DASHBOARD_PASSWORD)"))
    print("Health check: %s" % ("standalone/check_system.py present"
          if os.path.isfile(os.path.join(ROOT, "standalone", "check_system.py"))
          else "standalone/check_system.py NOT present yet"))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
