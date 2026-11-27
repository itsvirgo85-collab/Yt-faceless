# Setup — Run the System on Your Own Computer

This guide gets the YouTube faceless channel automation system running on
**your own Windows computer**. No Muse, no special account, no paid tools.
You need a Windows 10 or 11 PC, an internet connection, and about
30–45 minutes (most of it waiting for downloads). The only step that
needs a browser sign-in is Step 5 (YouTube API, about 10 minutes).

If anything below fails, run the health check in Step 7 — it tells you
exactly what is wrong and how to fix it.

> **Note:** the GitHub repo below is being created in parallel with this
> guide. If the link does not open yet, the repo is still being created —
> try again in a few minutes.

---

## Step 1 — Install Python 3.11 or newer

Python is the language the system's scripts are written in. You need
version 3.11 or higher.

1. Open this page in your browser:
   **https://www.python.org/downloads/windows/**
2. Download the latest **Windows installer (64-bit)** for a Python 3
   release (any 3.11 or higher is fine).
3. Run the installer. **Important:** on the very first screen, tick the
   box **"Add Python to PATH"** (at the bottom) *before* clicking
   "Install Now". If you miss this box, Python will not work from the
   command line and you will have to reinstall.
4. When the installer finishes, close it, then open a **new** Command
   Prompt (search for `cmd` in the Start menu) and type:

   ```text
   python --version
   ```

**Success looks like:** it prints a version number, e.g.
`Python 3.13.5` (any 3.11 or higher). If it says Python is "not
recognized", close the Command Prompt, reinstall, and make sure the
"Add Python to PATH" box is ticked.

---

## Step 2 — Install ffmpeg

ffmpeg is the free tool that stitches voice clips and images together
into a finished video. There is no installer — you download a folder
and tell Windows where it is.

1. Open this page in your browser:
   **https://www.gyan.dev/ffmpeg/builds/**
2. Under "release builds", download **`ffmpeg-release-essentials.zip`**
   (the smaller "essentials" build is enough for this system).
3. Right-click the downloaded ZIP file and choose **Extract All**.
4. Move the extracted folder somewhere permanent, for example
   `C:\ffmpeg` (do not leave it in Downloads — it will break if you
   ever clean that folder out). Inside it there is a `bin` folder, e.g.
   `C:\ffmpeg\ffmpeg-8.1.2-essentials_build\bin`.
5. Add that `bin` folder to PATH:
   - Press the Windows key, type **"Edit the system environment
     variables"**, and open it.
   - Click **Environment Variables**, then under "System variables"
     select **Path** and click **Edit**.
   - Click **New**, paste the full path to the `bin` folder, click OK
     on every window.
6. Open a **new** Command Prompt and type:

   ```text
   ffmpeg -version
   ```

**Success looks like:** it prints a version, e.g.
`ffmpeg version 8.1.2 ...`. If it says ffmpeg is "not recognized",
close the Command Prompt, open a new one, and re-check the folder
path you added — it must point at the `bin` folder, not the folder
above it.

---

## Step 3 — Get the system

You need the system's files on your computer. Pick one of the two ways:

**Way A — with git (recommended).** If you have git installed, open a
Command Prompt and run:

```text
git clone https://github.com/itsvirgo85-collab/Yt-faceless
```

If git is not installed, install **Git for Windows** first (download it
from the official Git for Windows site), then run the command above.

**Way B — without git.** Open the repo page in your browser
(`https://github.com/itsvirgo85-collab/Yt-faceless`),
click the green **Code** button, then **Download ZIP**. Unzip the file.

**Success looks like:** you have a folder called
`Yt-faceless` and inside it there is a file called
`README.md`. From now on, every command in this guide runs from inside
that folder:

```text
cd Yt-faceless
```

---

## Step 4 — Install the Python packages

The system keeps its Python packages in a private folder (a "virtual
environment") inside the project, so they never interfere with anything
else on your computer.

From inside the `Yt-faceless` folder, run these three
commands one at a time in Command Prompt:

```text
python -m venv .venv
.venv\Scripts\activate
pip install -r standalone/requirements-standalone.txt
```

- The first command creates the private folder (`.venv`). It takes a
  minute and prints nothing — that is normal.
- The second command switches your Command Prompt into that folder.
  You will see `(.venv)` appear at the start of the prompt line.
- The third installs the packages the system needs (a light list — no
  heavy voice models).

**Success looks like:** the last command finishes with no red error
text at the end (a few yellow warnings are fine). Whenever you open a
new Command Prompt to work on the system, run
`.venv\Scripts\activate` again first.

---

## Step 5 — One-time YouTube API setup (about 10 minutes)

This is the only step that needs a Google account and a browser
sign-in. It lets the system upload videos to your channel through
YouTube's official API, private-first (nothing ever goes public
automatically).

**Follow the exact steps in `docs/publish-runbook.md`, section 1**
("One-time API setup"). In short, that section walks you through:
creating a Google Cloud project, turning on the YouTube Data API v3,
setting the consent screen to External, creating a Desktop-app OAuth
client and downloading `client_secret.json`, doing one browser consent
run (which saves `token.json`), and setting the app to "In production".

Two rules from that section that matter most:

- **Never share or upload `client_secret.json` or `token.json`.**
  They are passwords for your channel. Keep them in your channel
  folder only.
- Set the app to **"In production"** — apps left in "Testing" get
  tokens that stop working after 7 days.

**Success looks like:** the health check in Step 7 passes its
credential checks (it confirms the secret and token files are present
and the token refreshes).

---

## Step 6 — Optional: free Pexels key for stock video clips

This step is **optional** — the system works without it.

If you want free stock video clips (B-roll) for your scenes, get a free
API key from **pexels.com/api** and set it as an environment variable
called `PEXELS_API_KEY` before running the scripts (how to set one is
explained in the script help — never paste the key into a file).

**Success looks like:** optional. Without a key, the system uses free
AI images instead (see the box at the bottom of this guide).

---

## Step 7 — Run the health check

This checks everything at once: Python, ffmpeg, the installed
packages, the voice engine, and your YouTube credentials.

- **Easiest:** double-click **`standalone\check.bat`**.
- Or, from a Command Prompt inside the project folder:

  ```text
  python standalone/check_system.py
  ```

**Success looks like:** the last line says **ALL CHECKS PASSED**.

If something says **FAIL**, read the one-line fix printed right next
to it and do what it says, then run the check again. Do not skip a
failing check and hope for the best — every later step depends on this
one passing.

> **Note on the voice test:** the health check includes a live voice
> test that you run on your own machine. It could not be verified on
> the machine this guide was written on (its network blocks the voice
> service), so if the voice check is the only thing that fails, that
> test is the one to look at first.

---

## Step 8 — Build your first Short

1. **Copy the template:**
   ```text
   xcopy /E /I channels\_template channels\my-channel
   ```
   (Use your own channel name instead of `my-channel` — lowercase
   letters, numbers and hyphens only.)
2. **Fill in `channels\my-channel\channel.yaml`** — channel name,
   handle, niche, voice, and brand colours. Every section needs a
   value. The plain defaults are slate `#1F2937` + amber `#F59E0B`.
3. **Keyword research.** Use the YouTube Data API search plus
   trendspyg (see `docs/keyword-research.md`). The rule is strict:
   **no verified volume = NO-GO**. Never use a volume, competition
   or CPC number that no live source actually returned.
4. **Run the pipeline, in order**, from the project folder (with the
   virtual environment activated):
   ```text
   python scripts/new_video.py --channel channels\my-channel --type short --keyword "<your keyword>"
   python scripts/make_voice.py --channel channels\my-channel --video 001-<keyword-slug>
   python scripts/build_short.py --channel channels\my-channel --video 001-<keyword-slug>
   python scripts/build_thumbnail.py --channel channels\my-channel --video 001-<keyword-slug> --variant A
   python scripts/quality_gates.py --channel channels\my-channel --video 001-<keyword-slug>
   ```
   (Replace `001-<keyword-slug>` with the video folder name
   `new_video.py` created. Use `--video` with the full folder name,
   e.g. `001-cooking-for-one`.)
5. **Watch the finished video yourself.** Check the picture, the
   voice, and the text on screen. Fix anything that looks wrong and
   re-run the step that made it.
6. **Publish private-first**, exactly as `docs/publish-runbook.md`
   describes: upload as Private, wait for the copyright check to say
   **"No issues found"**, and only then switch it to Public.

Full detail for every step above is in `README.md` (quickstart) and
`SYSTEM.md` (the full operations manual). The 7-day launch plan is in
`docs/launch-checklist.md`.

---

## Mac / Linux

Everything above works the same, with these differences:

- **Install Python and ffmpeg with your package manager:**
  - Mac (Homebrew): `brew install python ffmpeg`
  - Ubuntu / Debian: `sudo apt install python3 python3-venv ffmpeg`
- Use `python3` instead of `python` in the commands, and activate the
  virtual environment with `source .venv/bin/activate`.
- Run the health check with `bash standalone/check.sh` (or
  `python3 standalone/check_system.py`).
- The YouTube API setup (Step 5) is identical.

---

## What changed vs running inside Muse

Inside Muse, this system uses Muse-only tools. On your own computer
it uses free standalone replacements instead. Everything else — the
scripts, the pipeline, the channel config — is the same.

| Inside Muse | On your own computer |
| --- | --- |
| Muse voice (TTS CLI) | **edge-tts** — free Microsoft Edge voices (e.g. `en-US-GuyNeural`), no API key, installed with `pip install edge-tts`. The voice step picks it automatically outside Muse. |
| Muse image generation | **Pexels B-roll** (free API key, Step 6) for stock video, and **Pollinations.ai** for free AI images — no key needed, just open `https://image.pollinations.ai/prompt/<your prompt>`. Unregistered use is slow (about 1 image every 15 seconds) and may add a watermark; registering (free) removes both limits. The demo channel's AI images stay as examples. |
| vidIQ connector for keyword research | **YouTube Data API search** (100 searches a day, its own quota bucket, works with an API key for public search) **plus trendspyg** (Google Trends as a second signal). The no-verified-volume = NO-GO rule is unchanged. |
| Postiz | **Not needed.** Postiz is promotion only — the core pipeline (research → script → voice → visuals → build → publish) does not use it. |

---

## Quick reference

| What | Command / file |
| --- | --- |
| Check Python | `python --version` (needs 3.11+) |
| Check ffmpeg | `ffmpeg -version` |
| Get the system | `git clone https://github.com/itsvirgo85-collab/Yt-faceless` |
| Install packages | `pip install -r standalone/requirements-standalone.txt` (inside `.venv`) |
| Health check | Double-click `standalone\check.bat`, or `python standalone/check_system.py` |
| YouTube API setup | `docs/publish-runbook.md`, section 1 |
| Full manual | `SYSTEM.md` |
| Launch plan | `docs/launch-checklist.md` |
