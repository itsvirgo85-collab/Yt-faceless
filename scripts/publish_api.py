#!/usr/bin/env python3
"""Publish a video to YouTube via the YouTube Data API v3 (API-FIRST).

Built on googleapis/google-api-python-client (Apache-2.0). The browser
(YouTube Studio) remains the fallback; this module is the primary route.

QUOTA (Google's official Quota Calculator,
https://developers.google.com/youtube/data/determine_quota_cost,
last updated 2026-10-15 UTC — verified 27 Nov 2026):
  "Projects that enable the YouTube Data API have a default quota
  allocation of 100 search.list calls, 100 videos.insert calls, and
  10,000 units per day combined for all other endpoints."
  search.list and videos.insert have their OWN buckets: 100 calls/day
  each, cost 1 per call. So the real ceiling is 100 uploads/day per
  project — NOT the old ~1,600-units-per-upload rule (~6/day), which
  only survives on older cached copies of that page (last updated
  2025-08-28). Quotas reset at midnight Pacific Time and are per
  PROJECT, not per channel.
  Other costs (shared 10,000-unit pool): videos.update ~50,
  thumbnails.set ~50, playlistItems.insert ~50, captions.insert ~400.

ONE-TIME SETUP (per Google Cloud project, ~10 min + one browser consent):
  1. Google Cloud project -> enable YouTube Data API v3 (+ YouTube
     Analytics API for stats).
  2. OAuth consent screen -> User type External -> add the channel
     owner's Google account as a test user.
  3. Credentials -> Create OAuth client ID -> Desktop app -> download
     client_secret.json (NEVER commit it; path in channel.yaml).
  4. One browser consent run -> token.json saved, auto-refreshes.
     One token file per channel.
  5. Set the OAuth app publishing status to "In production" — apps left
     in "Testing" get refresh tokens that expire after 7 days.
CAVEATS: OAuth 2.0 only (no API-key-only uploads); private-first is the
safe pattern (privacyStatus=private + publishAt, flip to public later);
some brand-new projects start at 0 quota (check Cloud Console -> APIs &
Services -> YouTube Data API v3 -> Quotas first); more than the default
needs a YouTube API compliance audit.

LIVE UPLOAD IS UNTESTED in this session: no OAuth credentials exist
here and publishing is forbidden for this build. --dry-run and
--check-setup are the verified paths; live upload needs a real
client_secret.json + token.json and a human-approved run.

Usage:
  python3 scripts/publish_api.py --channel channels/<slug> --check-setup
  python3 scripts/publish_api.py --channel channels/<slug> --dry-run \\
      --video video.mp4 --title "Title" --description "Desc" [--tags a,b]
      [--playlist-id PLID] [--thumbnail thumb.jpg] [--captions caps.srt]
      [--privacy private] [--publish-at 2026-12-01T15:00:00Z]
  python3 scripts/publish_api.py --channel channels/<slug> --video video.mp4 \\
      --title "Title" --description "Desc" [same options]   # LIVE upload
  python3 scripts/publish_api.py --channel channels/<slug> \\
      --update-video VIDEO_ID [--title ...] [--description ...] [--privacy ...]
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from common import fail, load_channel_config
except ImportError:
    import yaml as _y

    def load_channel_config(d):
        with open(os.path.join(d, "channel.yaml"), encoding="utf-8") as fh:
            return _y.safe_load(fh) or {}, os.path.basename(d.rstrip("/"))

    def fail(m, c=2):
        print("ERROR: %s" % m, file=sys.stderr)
        sys.exit(c)

# Quota costs, per Google's Quota Calculator (2026-10-15 page).
# videos.insert / search.list live in their own 100-calls/day buckets;
# everything else draws from the shared 10,000-units/day pool.
QUOTA = {
    "videos.insert": {"cost": 1, "bucket": "uploads (100/day)"},
    "search.list": {"cost": 1, "bucket": "search (100/day)"},
    "videos.update": {"cost": 50, "bucket": "shared 10,000 units/day"},
    "thumbnails.set": {"cost": 50, "bucket": "shared 10,000 units/day"},
    "playlistItems.insert": {"cost": 50, "bucket": "shared 10,000 units/day"},
    "captions.insert": {"cost": 400, "bucket": "shared 10,000 units/day"},
}
SCOPES = ["https://www.googleapis.com/auth/youtube.upload",
          "https://www.googleapis.com/auth/youtube"]

# YouTube category IDs for the names channel.yaml allows.
CATEGORY_IDS = {
    "Film & Animation": "1", "Autos & Vehicles": "2", "Music": "10",
    "Pets & Animals": "15", "Sports": "17", "Travel & Events": "19",
    "Gaming": "20", "People & Blogs": "22", "Comedy": "23",
    "Entertainment": "24", "News & Politics": "25",
    "Howto & Style": "26", "Education": "27",
    "Science & Technology": "28", "Nonprofits & Activism": "29",
}


def quota_line(method):
    q = QUOTA[method]
    return "%s: %d unit(s) from %s bucket" % (method, q["cost"], q["bucket"])


def print_quota_plan(calls):
    """Print quota accounting for a planned list of API method names."""
    print("Quota plan (Google Quota Calculator, 2026-10-15 page):")
    total_shared = 0
    for method in calls:
        print("  - %s" % quota_line(method))
        if "100/day" not in QUOTA[method]["bucket"]:
            total_shared += QUOTA[method]["cost"]
    print("  Shared-pool total for this run: %d / 10,000 units/day" % total_shared)
    print("  Uploads bucket: %d / 100 videos.insert calls/day"
          % calls.count("videos.insert"))


def youtube_api_config(cfg, channel_dir):
    """Read the youtube_api section; fill neutral file defaults."""
    api = cfg.get("youtube_api") or {}
    if not isinstance(api, dict):
        fail("channel.yaml: 'youtube_api' must be a mapping")
    secrets = api.get("client_secrets_file") or "client_secret.json"
    token = api.get("token_file") or "token.json"
    # Relative paths resolve against the channel directory.
    if not os.path.isabs(secrets):
        secrets = os.path.join(channel_dir, secrets)
    if not os.path.isabs(token):
        token = os.path.join(channel_dir, token)
    privacy = api.get("privacy_default") or "private"
    if privacy not in ("private", "unlisted", "public"):
        fail("channel.yaml youtube_api.privacy_default must be "
             "private | unlisted | public, got %r" % privacy)
    return {"client_secrets_file": secrets, "token_file": token,
            "privacy_default": privacy,
            "publish_mode": api.get("publish_mode") or "api-first"}


def build_video_body(title, description, tags, category, language,
                     privacy, publish_at, made_for_kids):
    """Build the exact videos.insert request body (also used by --dry-run)."""
    if publish_at and privacy != "private":
        fail("--publish-at requires --privacy private "
             "(scheduled publishes must start private)")
    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags,
            "categoryId": category,
            "defaultLanguage": language,
        },
        "status": {
            "privacyStatus": privacy,
            "selfDeclaredMadeForKids": made_for_kids,
            "embeddable": True,
            "license": "youtube",
        },
    }
    if publish_at:
        body["status"]["publishAt"] = publish_at
    return body


def check_setup(api_cfg):
    """Verify client secrets + token without uploading anything."""
    print("Checking YouTube API setup...")
    secrets = api_cfg["client_secrets_file"]
    token = api_cfg["token_file"]
    ok = True
    if os.path.isfile(secrets):
        print("  OK: client secrets file exists: %s" % secrets)
    else:
        print("  MISSING: client secrets file: %s" % secrets)
        print("         Create a Desktop-app OAuth client in Google Cloud "
              "and save it here (never commit it).")
        ok = False
    if os.path.isfile(token):
        print("  OK: token file exists: %s" % token)
        try:
            from google.oauth2.credentials import Credentials
            from google.auth.transport.requests import Request
            creds = Credentials.from_authorized_user_file(token, SCOPES)
            if creds.expired and creds.refresh_token:
                creds.refresh(Request())
                with open(token, "w", encoding="utf-8") as fh:
                    fh.write(creds.to_json())
                print("  OK: token was expired and refreshed successfully.")
            elif creds.valid:
                print("  OK: token is valid (no refresh needed).")
            else:
                print("  STALE: token invalid and no refresh token — "
                      "re-run the browser consent flow once.")
                ok = False
        except Exception as exc:  # noqa: BLE001 - report, don't crash
            print("  ERROR: token file could not be loaded/refreshed: %s" % exc)
            ok = False
    else:
        print("  MISSING: token file: %s" % token)
        print("         Run one browser consent (Desktop-app OAuth flow) "
              "to create it. Live upload cannot run without it.")
        ok = False
    print("  Privacy default: %s | publish mode: %s"
          % (api_cfg["privacy_default"], api_cfg["publish_mode"]))
    if ok:
        print("Setup OK: ready for API publish.")
        return 0
    print("Setup INCOMPLETE: see the missing items above.")
    return 1


def get_service(api_cfg):
    """Build an authorised YouTube service. Never opens a browser here.

    If no token file exists, fail with setup instructions: the one-time
    consent must happen in a real browser, which this script cannot do.
    """
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build
    except ImportError:
        fail("google-api-python-client is not installed. Run: "
             "pip install -r scripts/requirements-github.txt "
             "(or use the project venv).")
    token = api_cfg["token_file"]
    if not os.path.isfile(token):
        fail("No token file at %s. Run one browser consent first "
             "(Desktop-app OAuth flow) to create it; see --check-setup "
             "and docs/github-integrations.md." % token)
    creds = Credentials.from_authorized_user_file(token, SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(token, "w", encoding="utf-8") as fh:
            fh.write(creds.to_json())
        print("Token refreshed.")
    if not creds.valid:
        fail("Token at %s is invalid and cannot be refreshed. "
             "Re-run the browser consent flow once." % token)
    return build("youtube", "v3", credentials=creds)


def live_upload(service, api_cfg, args, body):
    """Run videos.insert + optional thumbnail/playlist/captions. LIVE."""
    from googleapiclient.http import MediaFileUpload
    calls = ["videos.insert"]
    if args.thumbnail:
        calls.append("thumbnails.set")
    if args.playlist_id:
        calls.append("playlistItems.insert")
    if args.captions:
        calls.append("captions.insert")
    print_quota_plan(calls)
    if not os.path.isfile(args.video):
        fail("Video file not found: %s" % args.video)
    print("Uploading %s ..." % args.video)
    print("  BEFORE videos.insert — %s" % quota_line("videos.insert"))
    media = MediaFileUpload(args.video, resumable=True)
    req = service.videos().insert(part="snippet,status", body=body,
                                  media_body=media)
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status is not None:
            print("  upload progress: %d%%" % int(status.progress() * 100))
    video_id = resp["id"]
    print("  AFTER videos.insert — video id: %s" % video_id)
    if args.thumbnail:
        print("  BEFORE thumbnails.set — %s" % quota_line("thumbnails.set"))
        service.thumbnails().set(
            videoId=video_id,
            media_body=MediaFileUpload(args.thumbnail)).execute()
        print("  AFTER thumbnails.set — thumbnail applied.")
    if args.playlist_id:
        print("  BEFORE playlistItems.insert — %s"
              % quota_line("playlistItems.insert"))
        service.playlistItems().insert(
            part="snippet",
            body={"snippet": {"playlistId": args.playlist_id,
                              "resourceId": {"kind": "youtube#video",
                                             "videoId": video_id}}}).execute()
        print("  AFTER playlistItems.insert — added to playlist %s."
              % args.playlist_id)
    if args.captions:
        print("  BEFORE captions.insert — %s" % quota_line("captions.insert"))
        service.captions().insert(
            part="snippet",
            body={"snippet": {"videoId": video_id, "language": args.language,
                              "name": "English captions", "isDraft": False}},
            media_body=MediaFileUpload(args.captions)).execute()
        print("  AFTER captions.insert — captions uploaded.")
    print("Published via API: https://www.youtube.com/watch?v=%s" % video_id)
    print("Privacy: %s%s" % (body["status"]["privacyStatus"],
          ("; scheduled publishAt %s" % body["status"]["publishAt"])
          if "publishAt" in body["status"] else ""))
    return video_id


def live_update(service, args):
    """Run videos.update (title/description/privacy) on an existing video."""
    print_quota_plan(["videos.update"])
    body = {"id": args.update_video, "snippet": {}, "status": {}}
    if args.title:
        body["snippet"]["title"] = args.title
    if args.description:
        body["snippet"]["description"] = args.description
    if args.privacy:
        body["status"]["privacyStatus"] = args.privacy
    if not body["snippet"] and not body["status"]:
        fail("--update-video needs at least one of --title, "
             "--description, --privacy")
    print("  BEFORE videos.update — %s" % quota_line("videos.update"))
    resp = service.videos().update(
        part="snippet,status", body=body).execute()
    print("  AFTER videos.update — video id: %s" % resp["id"])
    return resp["id"]


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--channel", required=True,
                    help="Channel directory (channels/<slug>/) or its channel.yaml")
    ap.add_argument("--video", help="Video file to upload")
    ap.add_argument("--title", help="Video title (max 100 chars)")
    ap.add_argument("--description", default="",
                    help="Video description")
    ap.add_argument("--tags", default="",
                    help="Comma-separated tags")
    ap.add_argument("--playlist-id", default="",
                    help="Playlist ID to add the video to")
    ap.add_argument("--thumbnail", default="",
                    help="Thumbnail image file (thumbnails.set)")
    ap.add_argument("--captions", default="",
                    help="Captions file (.srt) to upload (captions.insert)")
    ap.add_argument("--privacy", default="",
                    choices=["", "private", "unlisted", "public"],
                    help="Privacy status (default: youtube_api.privacy_default, "
                         "normally private)")
    ap.add_argument("--publish-at", default="",
                    help="RFC 3339 publish time, e.g. 2026-12-01T15:00:00Z "
                         "(requires --privacy private)")
    ap.add_argument("--language", default="",
                    help="Video language code (default: channel.language)")
    ap.add_argument("--dry-run", action="store_true",
                    help="Build and print the exact request bodies WITHOUT "
                         "calling the API (no credentials needed)")
    ap.add_argument("--check-setup", action="store_true",
                    help="Verify client secrets + token files exist and the "
                         "token refreshes, without uploading")
    ap.add_argument("--update-video", default="",
                    help="Update an existing video's metadata instead of "
                         "uploading (videos.update, 50 units)")
    args = ap.parse_args()

    cfg, _slug = load_channel_config(args.channel)
    channel_dir = cfg["_channel_dir"]
    api_cfg = youtube_api_config(cfg, channel_dir)

    if args.check_setup:
        sys.exit(check_setup(api_cfg))

    upload_defaults = cfg.get("upload_defaults") or {}
    category_name = upload_defaults.get("category") or "Howto & Style"
    if category_name not in CATEGORY_IDS:
        fail("upload_defaults.category %r is not in the known YouTube "
             "category map (%s). Add it to CATEGORY_IDS in publish_api.py."
             % (category_name, ", ".join(sorted(CATEGORY_IDS))))
    category = CATEGORY_IDS[category_name]
    language = args.language or cfg.get("channel", {}).get("language") or "en"
    privacy = args.privacy or api_cfg["privacy_default"]
    made_for_kids = (upload_defaults.get("audience") == "Made for kids")
    tags = [t.strip() for t in args.tags.split(",") if t.strip()]

    if args.update_video:
        service = get_service(api_cfg)
        live_update(service, args)
        return

    if not args.video or not args.title:
        fail("--video and --title are required (or use --update-video / "
             "--check-setup)")
    if len(args.title) > 100:
        fail("Title is %d chars; YouTube allows max 100." % len(args.title))

    body = build_video_body(args.title, args.description, tags, category,
                            language, privacy, args.publish_at or None,
                            made_for_kids)
    calls = ["videos.insert"]
    if args.thumbnail:
        calls.append("thumbnails.set")
    if args.playlist_id:
        calls.append("playlistItems.insert")
    if args.captions:
        calls.append("captions.insert")

    if args.dry_run:
        print("DRY RUN — no API calls made, no credentials needed.")
        print_quota_plan(calls)
        print("\n-- videos.insert request --")
        print("part: snippet,status")
        print(json.dumps(body, indent=2, ensure_ascii=False))
        print("media: %s (resumable upload)" % args.video)
        if args.thumbnail:
            print("\n-- thumbnails.set request --")
            print(json.dumps({"videoId": "<new video id>",
                              "media": args.thumbnail}, indent=2))
        if args.playlist_id:
            print("\n-- playlistItems.insert request --")
            print(json.dumps({"part": "snippet",
                              "snippet": {"playlistId": args.playlist_id,
                                          "resourceId": {"kind": "youtube#video",
                                                         "videoId": "<new video id>"}}},
                             indent=2))
        if args.captions:
            print("\n-- captions.insert request --")
            print(json.dumps({"part": "snippet",
                              "snippet": {"videoId": "<new video id>",
                                          "language": language,
                                          "name": "English captions",
                                          "isDraft": False},
                              "media": args.captions}, indent=2))
        print("\nDry run complete. Nothing was uploaded.")
        return

    service = get_service(api_cfg)
    live_upload(service, api_cfg, args, body)


if __name__ == "__main__":
    main()
