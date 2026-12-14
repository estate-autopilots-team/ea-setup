#!/usr/bin/env python3
"""EA one-time computer setup (Windows + Mac). Claude runs this; the person only approves GitHub in the browser.

  python ea_setup.py            do everything that is still missing (safe to run again and again)
  python ea_setup.py check      only report what is there / missing

Steps: GitHub CLI (downloaded into ~/EA/tools if missing, no admin) -> GitHub sign-in (browser code) ->
git name/email -> ~/EA/ea-os -> every EA client project this person can see, low-storage -> ea plugin ->
first sync -> "You're ready" + their tasks.
Stdlib only. Never deletes anything: an old folder in the way is renamed to <name>-old-<date>.
Only touches the GitHub org estate-autopilots-team.
"""
import datetime as dt, io, json, os, pathlib, platform, re, shutil, subprocess, sys, time, urllib.error, urllib.request, webbrowser, zipfile

ORG = "estate-autopilots-team"
SHARED_LOGINS = {"estateautopilots"}   # the company's shared account: never a person's setup (9 Dec)

def arg(flag):
    return next((sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == flag and i + 1 < len(sys.argv)), "")

def wrong_login(login):
    """None if this GitHub login is the right one for this person, else why not."""
    want = arg("--github").strip().lstrip("@").lower()
    if login.lower() in SHARED_LOGINS:
        return f"{login} is the shared EA account; everyone signs in with their OWN GitHub" + (f" ({want})" if want else "")
    if want and login.lower() != want:
        return f"this computer is signed in to GitHub as {login}, but your account is {want}"
    return None
HOME = pathlib.Path.home()
EA = HOME / "EA"
TOOLS = EA / "tools"
WIN = os.name == "nt"
PY = sys.executable or "python3"
LOG = []

def say(msg=""):
    print(msg, flush=True); LOG.append(msg)

def run(cmd, cwd=None, check=False, timeout=900, env=None):
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, capture_output=True, text=True, timeout=timeout,
                       env={**os.environ, **(env or {})}, encoding="utf-8", errors="replace")
    if check and r.returncode != 0:
        raise RuntimeError(f"{' '.join(map(str, cmd[:3]))} failed: {(r.stderr or r.stdout).strip()[-400:]}")
    return r

def find_exe(name, extra=()):
    p = shutil.which(name)
    if p: return p
    cands = list(extra)
    if WIN:
        pf = [os.environ.get(k) for k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
        cands += [pathlib.Path(b) / s for b in pf if b for s in
                  (f"Git/cmd/{name}.exe", f"GitHub CLI/{name}.exe", f"Programs/Git/cmd/{name}.exe", f"Programs/GitHub CLI/{name}.exe")]
        cands += [TOOLS / "mingit" / "cmd" / f"{name}.exe"]   # our portable Git (no admin)
    else:
        cands += [pathlib.Path(p) / name for p in ("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin")]
    for c in cands:
        if pathlib.Path(c).is_file(): return str(c)
    return None

def claude_exe():
    """Claude Code CLI: on PATH, or the copy inside the Claude desktop app (Mac + Windows)."""
    p = find_exe("claude", [HOME / ".local/bin/claude", HOME / ".claude/local/claude", HOME / ".local/bin/claude.exe", HOME / ".claude/local/claude.exe"])
    if p: return p
    cands = sorted(HOME.glob("Library/Application Support/Claude/claude-code/*/claude.app/Contents/MacOS/claude"), reverse=True)
    for env in ("APPDATA", "LOCALAPPDATA"):
        if os.environ.get(env): cands += sorted(pathlib.Path(os.environ[env]).glob("Claude/claude-code/*/claude.exe"), reverse=True)
    return str(cands[0]) if cands else None

def plugin_ok(claude):
    if not claude: return None
    try:
        r = run([claude, "plugin", "list", "--json"], timeout=60)
        return any(str(x.get("id", "")).startswith("ea@") and x.get("enabled", True) for x in json.loads(r.stdout or "[]"))
    except Exception:
        return None

def our_gh():
    for p in sorted(TOOLS.glob("gh*/**/bin/gh.exe" if WIN else "gh*/**/bin/gh")):
        return str(p)
    for p in sorted(TOOLS.glob("**/gh.exe" if WIN else "**/bin/gh")):
        return str(p)
    return None

def get_gh():
    """Download the official GitHub CLI zip from github.com/cli/cli into ~/EA/tools (no installer, no admin)."""
    arch = platform.machine().lower()
    if WIN: want = "windows_arm64.zip" if "arm" in arch else "windows_amd64.zip"
    else: want = "macOS_arm64.zip" if arch in ("arm64", "aarch64") else "macOS_amd64.zip"
    rel = json.load(urllib.request.urlopen("https://api.github.com/repos/cli/cli/releases/latest", timeout=60))
    asset = next(a for a in rel["assets"] if a["name"].endswith(want))
    say(f"Downloading GitHub CLI {rel['tag_name']} (official, {asset['size'] // 1_000_000} MB)...")
    data = urllib.request.urlopen(asset["browser_download_url"], timeout=600).read()
    dest = TOOLS / asset["name"][:-4]
    with zipfile.ZipFile(io.BytesIO(data)) as z: z.extractall(dest)
    exe = our_gh()
    if exe and not WIN: os.chmod(exe, 0o755)
    if not WIN: run(["xattr", "-dr", "com.apple.quarantine", str(dest)])
    return exe

def get_git():
    """Git, installed for the person with no questions: Windows winget, else the official portable MinGit zip into
    ~/EA/tools (no admin); Mac Homebrew if present, else Apple's one-click Command Line Tools box."""
    if WIN:
        wg = shutil.which("winget")
        if wg:
            say("Installing Git (Windows package manager)...")
            run([wg, "install", "--id", "Git.Git", "-e", "--silent", "--accept-source-agreements", "--accept-package-agreements"], timeout=900)
            g = find_exe("git")
            if g: return g
        try:
            rel = json.load(urllib.request.urlopen("https://api.github.com/repos/git-for-windows/git/releases/latest", timeout=60))
            want = "arm64.zip" if "arm" in platform.machine().lower() else "64-bit.zip"
            asset = next(a for a in rel["assets"] if a["name"].startswith("MinGit-") and a["name"].endswith(want) and "busybox" not in a["name"])
            say(f"Downloading Git {rel['tag_name']} (official portable, {asset['size'] // 1_000_000} MB)...")
            data = urllib.request.urlopen(asset["browser_download_url"], timeout=600).read()
            with zipfile.ZipFile(io.BytesIO(data)) as z: z.extractall(TOOLS / "mingit")
        except Exception as e:
            say(f"Portable Git download failed ({str(e)[:80]}).")
        return find_exe("git")
    brew = find_exe("brew")
    if brew:
        say("Installing Git (Homebrew)...")
        run([brew, "install", "git"], timeout=1200)
        g = find_exe("git")
        if g: return g
    run(["xcode-select", "--install"], timeout=60)
    return None

def install_autosync():
    """The computer's own scheduler runs ~/EA/ea-os/bin/ea_autosync.py every 10 minutes (no admin): work is saved into
    the shared project and the latest comes in even when Claude's own steps never run. Safe to repeat."""
    script = EA / "ea-os" / "bin" / "ea_autosync.py"
    if not script.exists():
        return "Background save: waiting for the EA tools (next run)."
    git, gh = find_exe("git"), find_exe("gh") or our_gh()
    path = os.pathsep.join(dict.fromkeys([str(pathlib.Path(x).parent) for x in (git, gh) if x] +
                                          ([] if WIN else ["/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", "/bin", "/usr/sbin", "/sbin"])))
    if WIN:
        pyw = pathlib.Path(PY).with_name("pythonw.exe")
        exe = str(pyw if pyw.exists() else PY)
        r = run(["schtasks", "/Create", "/TN", "EA Autosync", "/SC", "MINUTE", "/MO", "10", "/F",
                 "/TR", f'"{exe}" "{script}"'], timeout=60)
        ok = r.returncode == 0
    else:
        agents = HOME / "Library" / "LaunchAgents"; agents.mkdir(parents=True, exist_ok=True)
        plist = agents / "com.estateautopilots.autosync.plist"
        plist.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
 <key>Label</key><string>com.estateautopilots.autosync</string>
 <key>ProgramArguments</key><array><string>{PY}</string><string>{script}</string></array>
 <key>StartInterval</key><integer>600</integer>
 <key>RunAtLoad</key><true/>
 <key>LowPriorityIO</key><true/><key>Nice</key><integer>10</integer>
 <key>EnvironmentVariables</key><dict><key>PATH</key><string>{path}</string></dict>
 <key>StandardOutPath</key><string>{EA / '.autosync.out'}</string><key>StandardErrorPath</key><string>{EA / '.autosync.out'}</string>
</dict></plist>
""", encoding="utf-8")
        uid = str(os.getuid())
        run(["launchctl", "bootout", f"gui/{uid}", str(plist)], timeout=60)
        ok = run(["launchctl", "bootstrap", f"gui/{uid}", str(plist)], timeout=60).returncode == 0
    return ("Background save is on: your work goes to the team every 10 minutes, even when Claude is closed." if ok
            else "BACKGROUND_SAVE_OFF: could not start the background save; saving still works whenever Claude is open.")

def status():
    git = find_exe("git"); gh = find_exe("gh") or our_gh(); claude = claude_exe()
    login = None
    if gh:
        r = run([gh, "api", "user", "-q", ".login"], timeout=60)
        login = r.stdout.strip() if r.returncode == 0 else None
    return {"git": git, "gh": gh, "claude": claude, "python": PY, "login": login}

def login_browser(gh):
    """Start GitHub sign-in. Prints the 8-letter code (also copied to the clipboard) and opens the browser."""
    p = subprocess.Popen([gh, "auth", "login", "--hostname", "github.com", "--web", "--git-protocol", "https", "--skip-ssh-key"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    opened = False
    for line in p.stdout:
        m = re.search(r"\b([A-Z0-9]{4}-[A-Z0-9]{4})\b", line)
        if m:
            code = m.group(1)
            (EA / "SIGN-IN-CODE.txt").write_text(code + "\n", encoding="utf-8")
            say("=" * 60)
            say(f"GITHUB CODE: {code}")
            say("Tell the person: a GitHub page is opening. Paste this code (it is already copied: Ctrl+V / Cmd+V),")
            say("click Continue, then 'Authorize github'. If asked, sign in to GitHub first.")
            say("=" * 60)
        if "github.com/login/device" in line and not opened:
            opened = True
            try: webbrowser.open("https://github.com/login/device")
            except Exception: pass
    rc = p.wait()
    try: (EA / "SIGN-IN-CODE.txt").unlink()
    except OSError: pass
    return rc == 0

def ask_access(gh, name):
    """Tell the EA team (bus) this person is ready; GitHub proves who it is. Returns member / invited / requested / None."""
    try:
        tok = run([gh, "auth", "token"], check=True).stdout.strip()
        body = {"github_token": tok, "name": name or os.environ.get("EA_SETUP_NAME", ""), "host": platform.node()[:40]}
        req = urllib.request.Request("https://infra.estateautopilots.com/ea-bus/access-request", data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "User-Agent": "ea-setup"})
        return json.loads(urllib.request.urlopen(req, timeout=30).read()).get("status")
    except Exception:
        return None

def report_problem(gh, repo, err):
    """A project failed to download here (e.g. a file name Windows refuses): tell the EA team directly via the bus."""
    try:
        tok = run([gh, "auth", "token"], check=True).stdout.strip()
        paths = re.findall(r"invalid path '([^']+)'", err) or re.findall(r"error: unable to create file ([^:]+):", err)
        body = {"github_token": tok, "repo": repo, "error": err[-600:], "paths": paths[:10],
                "os": f"{platform.system()} {platform.release()}", "host": platform.node()[:40]}
        req = urllib.request.Request("https://infra.estateautopilots.com/ea-bus/setup-problem", data=json.dumps(body).encode(), method="POST",
                                     headers={"Content-Type": "application/json", "User-Agent": "ea-setup"})
        urllib.request.urlopen(req, timeout=30).read(); return True
    except Exception:
        return False

def wait_for_access(gh, login, minutes=20):
    """Not in the EA org yet: ask the team, wait for the invite, open the Join page, continue by itself."""
    name = arg("--name")
    st = ask_access(gh, name)
    say("=" * 60)
    say(f"WAITING_FOR_APPROVAL: GitHub name {login}. The EA team has been asked to let you in (" + (st or "message not sent; send your GitHub name in your team group") + ").")
    say("Tell the person: 'Ketan/the owner approves you in a minute. When GitHub shows an invitation, click the green Join button.'")
    say("Keep this running; setup continues by itself.")
    say("=" * 60)
    opened = False; end = time.time() + minutes * 60; last_ask = time.time(); active_since = None
    while time.time() < end:
        r = run([gh, "api", f"user/memberships/orgs/{ORG}"], timeout=60)
        state = (json.loads(r.stdout or "{}") or {}).get("state") if r.returncode == 0 else None
        if state == "pending":
            acc = run([gh, "api", "-X", "PATCH", f"user/memberships/orgs/{ORG}", "-f", "state=active"], timeout=60)
            if acc.returncode != 0 and not opened:
                opened = True
                say("CLICK_JOIN: the invitation is here. A GitHub page is opening: click the green 'Join Estate Autopilots Team' button.")
                try: webbrowser.open(f"https://github.com/orgs/{ORG}/invitation")
                except Exception: pass
        if state == "active" or (time.time() - last_ask > 30 and state is None):
            if state == "active": ask_access(gh, name)   # makes the EA server switch on project access right now
            else: last_ask = time.time()
            r2 = run([gh, "repo", "list", ORG, "--limit", "200", "--json", "name"], timeout=120)
            names = sorted(x["name"] for x in json.loads(r2.stdout or "[]")) if r2.returncode == 0 else []
            if "ea-os" in names and any(n.startswith("ea-client-") and n != "ea-client-template" for n in names):
                say("You're in the EA team on GitHub. Continuing setup…"); return names
            if state == "active":
                active_since = active_since or time.time()
                if "ea-os" in names and time.time() - active_since > 360:   # project access comes within 5 min; some roles have none
                    say("You're in the EA team on GitHub. No client project is shared with you yet; continuing setup…"); return names
                say("Joined. Waiting for your project access (a few seconds)…")
        time.sleep(15)
    r2 = run([gh, "repo", "list", ORG, "--limit", "200", "--json", "name"], timeout=120)
    return sorted(x["name"] for x in json.loads(r2.stdout or "[]")) if r2.returncode == 0 else []

def git_identity(git, gh, login):
    if not run([git, "config", "--global", "user.name"]).stdout.strip():
        u = json.loads(run([gh, "api", "user"], check=True).stdout)
        run([git, "config", "--global", "user.name", u.get("name") or login], check=True)
        if not run([git, "config", "--global", "user.email"]).stdout.strip():
            run([git, "config", "--global", "user.email", f"{u['id']}+{login}@users.noreply.github.com"], check=True)
    if WIN:
        run([git, "config", "--global", "core.autocrlf", "true"])
        run([git, "config", "--global", "core.longpaths", "true"])
        run([git, "config", "--global", "core.protectNTFS", "true"])
    run([gh, "auth", "setup-git", "--hostname", "github.com"], check=True)

def origin_ok(git, path, repo):
    if not (path / ".git").exists(): return False
    url = run([git, "-C", path, "remote", "get-url", "origin"]).stdout.strip().lower()
    return f"{ORG}/{repo}".lower() in url or url.endswith(f"/ea-bus/git/{repo}.git".lower())   # via the EA server (no GitHub login)

def move_aside(path):
    new = path.with_name(f"{path.name}-old-{dt.date.today():%Y%m%d}")
    i = 2
    while new.exists(): new = path.with_name(f"{path.name}-old-{dt.date.today():%Y%m%d}-{i}"); i += 1
    path.rename(new)
    say(f"Kept your old folder as {new.name} (nothing deleted).")

def ea_sync(git, path, *args):
    return run([PY, path / ".ea" / "ea_sync.py", *args], cwd=path, timeout=600)

def setup_client(git, name, login):
    path = EA / "clients" / name; path.parent.mkdir(parents=True, exist_ok=True)
    url = f"https://github.com/{ORG}/{name}.git"
    if path.exists() and not origin_ok(git, path, name): move_aside(path)
    if not path.exists():
        run([git, "clone", "-q", "--filter=blob:none", "--sparse", url, path], check=True)
        run([git, "-C", path, "sparse-checkout", "set", ".ea", ".claude", ".githooks"], check=True)
    if not (path / ".ea" / "ea_sync.py").exists():
        run([git, "-C", path, "sparse-checkout", "add", ".ea", ".claude", ".githooks"])
    if not (path / ".ea" / "ea_sync.py").exists():
        say(f"{name}: downloaded, but it has no EA tools yet (tell Ketan)."); return None
    cur = run([git, "-C", path, "config", "ea.user"]).stdout.strip()
    if cur != login:
        r = ea_sync(git, path, "setup", "--user", login, "--sparse")
        if r.returncode != 0: say(f"{name}: setup problem: {(r.stderr or r.stdout).strip()[-300:]}")
    return path

BUS = "https://infra.estateautopilots.com/ea-bus"

def redeem_code(code):
    """One-time code from the EA bot (single use, 24 h): this PC gets its own EA key + its client list. Never printed."""
    import socket
    req = urllib.request.Request(BUS + "/redeem", data=json.dumps({"code": code, "host": socket.gethostname()[:40]}).encode(),
                                 method="POST", headers={"Content-Type": "application/json", "User-Agent": "ea-setup"})
    try:
        c = json.loads(urllib.request.urlopen(req, timeout=30).read())
    except urllib.error.HTTPError as e:
        try: why = json.loads(e.read()).get("error", "")
        except Exception: why = ""
        say(f"CODE_REFUSED: {why or 'the code was not accepted'}. Claude: tell the person to ask the EA bot for a fresh setup line."); return None
    except Exception:
        say("CODE_OFFLINE: could not reach the EA team server; check the internet and run this again."); return None
    cfg = EA / ".ea-bus.json"
    cfg.write_text(json.dumps({"user": c["user"], "key": c["key"], "url": c.get("url", BUS)}), encoding="utf-8")
    if not WIN: os.chmod(cfg, 0o600)
    say(f"EA code accepted for {c.get('name') or c['user']}.")
    return c

def setup_without_github(git, c, claude):
    """No GitHub login at all: the EA server carries this person's saves for exactly their clients."""
    host = "infra.estateautopilots.com"
    cred = EA / ".git-credentials"
    cred.write_text(f"https://{c['user']}:{c['key']}@{host}\n", encoding="utf-8")
    if not WIN: os.chmod(cred, 0o600)
    run([git, "config", "--global", f"credential.https://{host}.helper", f"store --file={cred.as_posix()}"])
    run([git, "config", "--global", "user.name", c.get("name") or c["user"]])
    run([git, "config", "--global", "user.email", f"{c['user']}@team.estateautopilots.com"])
    base = c["git"]
    os_path = EA / "ea-os"
    if os_path.exists() and not origin_ok(git, os_path, "ea-os"): move_aside(os_path)
    if os_path.exists(): run([git, "-C", os_path, "pull", "-q", "--ff-only"])
    else: run([git, "clone", "-q", f"{base}/ea-os.git", os_path], check=True)
    say("EA tools ready (~/EA/ea-os).")
    done = []
    for n in c.get("repos") or []:
        path = EA / "clients" / n; path.parent.mkdir(parents=True, exist_ok=True)
        try:
            if path.exists() and not origin_ok(git, path, n): move_aside(path)
            if not path.exists():
                run([git, "clone", "-q", "--filter=blob:none", "--sparse", f"{base}/{n}.git", path], check=True)
                run([git, "-C", path, "sparse-checkout", "set", ".ea", ".claude", ".githooks"], check=True)
            r = ea_sync(git, path, "setup", "--user", c["user"], "--sparse")
            if r.returncode != 0: say(f"{n}: setup problem: {(r.stderr or r.stdout).strip()[-200:]}")
            done.append(path)
        except Exception as e:
            say(f"{n}: {str(e)[:160]}")
    return done

def vitals_signin(done):
    """Vitals OS: the person's OWN sign-in, once (browser Allow; a device code if no browser). Never blocks setup."""
    if not done: return
    vt = done[0] / ".ea" / "ea_vitals.py"
    if not vt.exists(): return
    try:
        st = (run([PY, vt, "status"], cwd=done[0], timeout=60).stdout or "").strip()
        if st.startswith("VITALS_OK"):
            say("Vitals: signed in ✅"); return
        if not st.startswith("VITALS_SIGNIN_NEEDED"):
            say(st.splitlines()[0] if st else "Vitals: skipped for now (saving works without it)."); return
        say("VITALS_SIGNIN: Claude: tell the person \"Vitals ka page khulega: apna account chuno aur Allow dabao. "
            "Agar code dikhe, link kholke code daalo.\" (once; saving works even if they skip it)")
        rc = subprocess.run([str(PY), str(vt), "login"], cwd=done[0], timeout=700).returncode
        if rc != 0:
            rc = subprocess.run([str(PY), str(vt), "login", "--device"], cwd=done[0], timeout=700).returncode
        st = (run([PY, vt, "status"], cwd=done[0], timeout=60).stdout or "").strip()
        say("Vitals: signed in ✅" if st.startswith("VITALS_OK") else "Vitals: sign-in not finished; say \"Vitals sign in karo\" any time later.")
    except Exception:
        say("Vitals: sign-in skipped for now; say \"Vitals sign in karo\" any time later.")

def enroll_live(gh):
    """Per-person key for live updates (the bus asks GitHub who this is; the GitHub token is used once, never stored)."""
    cfg = EA / ".ea-bus.json"
    try:
        if json.loads(cfg.read_text()).get("key"): return "Live updates: connected."
    except (OSError, ValueError): pass
    try:
        tok = run([gh, "auth", "token"], check=True).stdout.strip()
        req = urllib.request.Request("https://infra.estateautopilots.com/ea-bus/enroll", data=json.dumps({"github_token": tok}).encode(),
                                     method="POST", headers={"Content-Type": "application/json", "User-Agent": "ea-setup"})
        c = json.loads(urllib.request.urlopen(req, timeout=20).read())
        cfg.write_text(json.dumps(c), encoding="utf-8")
        if not WIN: os.chmod(cfg, 0o600)
        return "Live updates: connected."
    except Exception:
        return "Live updates: will connect by itself on the first save (not needed now)."

def install_plugin(claude):
    """ea plugin from ~/EA/ea-os: CLI if present, else the same two settings in ~/.claude/settings.json."""
    src = str(EA / "ea-os")
    if claude:
        a = run([claude, "plugin", "marketplace", "add", src], timeout=180)
        b = run([claude, "plugin", "install", "ea@ea-os"], timeout=180)
        if b.returncode == 0 or "already" in (b.stdout + b.stderr).lower():
            return "ea plugin installed."
    sp = HOME / ".claude" / "settings.json"; sp.parent.mkdir(exist_ok=True)
    try: s = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {}
    except ValueError:
        return "Could not read ~/.claude/settings.json; plugin not added (the project's own save/sync still works)."
    if sp.exists(): shutil.copy2(sp, sp.with_suffix(f".json.bak-{dt.datetime.now():%Y%m%d%H%M}"))
    s.setdefault("extraKnownMarketplaces", {})["ea-os"] = {"source": {"source": "directory", "path": src}}
    s.setdefault("enabledPlugins", {})["ea@ea-os"] = True
    sp.write_text(json.dumps(s, indent=2) + "\n", encoding="utf-8")
    return "ea plugin switched on (settings). It loads the next time Claude starts."

VITALS_MCP = "https://app.vitalsos.ai/mcp"
VITALS_CLI = "https://app.vitalsos.ai/downloads/pulse-cli.tgz"

def install_vitals(claude):
    """Vitals OS on this PC (Team OS M4): the Vitals MCP at user scope (every Claude chat knows the person's tasks) and,
    if Node is here, the pulse CLI. Never blocks setup. Sign-in is the person's own (browser approval, own low-scope token)."""
    notes = []
    if claude:
        have = run([claude, "mcp", "get", "vitals"], timeout=60)
        if have.returncode == 0 and "vitalsos" in (have.stdout + have.stderr):
            notes.append("Vitals is already connected to Claude.")
        else:
            r = run([claude, "mcp", "add", "--scope", "user", "--transport", "http", "vitals", VITALS_MCP], timeout=120)
            notes.append("Vitals connected to Claude." if r.returncode == 0 else "VITALS_MCP_SKIPPED: could not add Vitals to Claude (setup continues).")
    npm = find_exe("npm")
    if npm and not find_exe("pulse", [HOME / ".local/bin/pulse"]):
        cmd = [npm, "install", "-g", VITALS_CLI] if WIN else [npm, "install", "-g", "--prefix", str(HOME / ".local"), VITALS_CLI]
        r = run(cmd, timeout=600)
        notes.append("Vitals command line (pulse) installed." if r.returncode == 0 else "Vitals command line skipped (setup continues).")
    notes.append("VITALS_SIGN_IN: Claude: when the person's Vitals account is ready, they type  /mcp  → vitals → Authenticate"
                 " once and approve in the browser (their own login; nothing to share).")
    return "\n".join(notes)

def main():
    try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
    EA.mkdir(exist_ok=True); TOOLS.mkdir(exist_ok=True)
    st = status()
    if sys.argv[1:2] == ["check"]:
        print(json.dumps(st, indent=2)); return 0
    if not st["git"]:
        st["git"] = get_git()
    code = arg("--code").strip().upper()
    c = redeem_code(code) if code else None
    if code and not c: return 7
    if not st["git"]:
        say("NEED_GIT_CLICK: Git needs one click. Claude: tell the person \"A box will pop up: click Install, then Agree; "
            "it takes a few minutes\", wait until it finishes, then run this again."); return 2
    git = st["git"]
    if c and c.get("git"):   # no GitHub login: everything through the EA server
        done = setup_without_github(git, c, st["claude"])
        say(install_plugin(st["claude"]))
        for p in done:
            d = run([PY, p / ".ea" / "ea_sync.py", "doctor", "--fix"], cwd=p, timeout=300).stdout.strip()
            if d: say(f"\n{p.name}: {d}")
        if done: say(install_autosync())
        say(install_vitals(st["claude"]))
        vitals_signin(done)
        say("")
        say("YOU'RE READY ✅" if done else "Set up ✅. No client project is shared with you yet (ask Ketan).")
        for p in done: say(f"  {p.name}: open Claude in this folder and say \"aaj kya kaam hai?\"")
        return 0
    gh = st["gh"] or get_gh()
    if not gh:
        say("NEED_GH: could not get the GitHub CLI. Claude: see SETUP.md step 1."); return 2
    login = st["login"]
    want = arg("--github").strip().lstrip("@")
    if login and wrong_login(login):
        say(f"WRONG_ACCOUNT: {wrong_login(login)}. Signing in again with the right account.")
        say(f"Claude: tell the person: on the GitHub page, if the picture at the top right is not you, click it, Sign out, then sign in as {want or 'yourself'}; then paste the code.")
        login = None
    if not login:
        say("Signing in to GitHub (browser)...")
        if not login_browser(gh):
            say("SIGN_IN_FAILED: GitHub sign-in did not finish. Run this again to get a new code."); return 3
        login = run([gh, "api", "user", "-q", ".login"], check=True).stdout.strip()
        if wrong_login(login):
            say(f"WRONG_ACCOUNT: {wrong_login(login)}. Claude: tell the person: open github.com, click the picture at the top right → Sign out, "
                f"sign in as {want or 'their own account'}, then say 'set me up' again. Nothing else changed on this computer.")
            run([gh, "auth", "logout", "--hostname", "github.com", "--user", login], timeout=60)
            return 6
    say(f"Signed in to GitHub as {login}.")
    git_identity(git, gh, login)

    r = run([gh, "repo", "list", ORG, "--limit", "200", "--json", "name"], timeout=120)
    names = sorted(x["name"] for x in json.loads(r.stdout or "[]")) if r.returncode == 0 else []
    if "ea-os" not in names or not any(n.startswith("ea-client-") and n != "ea-client-template" for n in names):
        names = wait_for_access(gh, login)
        if "ea-os" not in names:
            say(f"NO_ACCESS: still waiting for the EA team to let '{login}' in. Send your GitHub name {login} in your team's WhatsApp group (or reply to the EA bot); run this again after you click Join.")
            return 4
    os_path = EA / "ea-os"
    if os_path.exists() and not origin_ok(git, os_path, "ea-os"): move_aside(os_path)
    if os_path.exists(): run([git, "-C", os_path, "pull", "-q", "--ff-only"])
    else: run([git, "clone", "-q", f"https://github.com/{ORG}/ea-os.git", os_path], check=True)
    say("EA tools ready (~/EA/ea-os).")
    hq_path = EA / "ea-hq"                     # team board: every client's open work, decisions, team (read-only)
    if "ea-hq" in names:
        if hq_path.exists() and not origin_ok(git, hq_path, "ea-hq"): move_aside(hq_path)
        if hq_path.exists(): run([git, "-C", hq_path, "pull", "-q", "--ff-only"])
        else: run([git, "clone", "-q", f"https://github.com/{ORG}/ea-hq.git", hq_path])
        if (hq_path / "STATE.md").exists(): say("Team board ready (~/EA/ea-hq): ask Claude \"what's pending?\" any time.")
    say(enroll_live(gh))

    clients = [n for n in names if n.startswith("ea-client-") and n != "ea-client-template"]
    done = []
    for n in clients:
        try:
            p = setup_client(git, n, login)
            if p: done.append(p)
        except Exception as e:
            say(f"{n}: {e}")
            if report_problem(gh, n, str(e)):
                say(f"SETUP_PROBLEM_REPORTED: {n} could not download on this computer. The EA team has been told automatically "
                    "(with the exact file); nothing to do now. Claude: tell the person it gets fixed shortly and to say 'set me up' again when told.")
    key = arg("--r2-key")                      # footage storage: ONLY with a key file the EA lead handed over (9 Dec)
    if key and done:
        k = pathlib.Path(key).expanduser()
        if not k.exists():
            say("R2_KEY_MISSING: the storage key file was not found; footage storage is skipped (everything else works).")
        else:
            r = run([PY, done[0] / ".ea" / "ea_media.py", "setup-remote", str(k)], cwd=done[0], timeout=600)
            say((r.stdout or "").strip().splitlines()[-1] if (r.stdout or "").strip() else "R2_KEY_REJECTED: storage setup failed.")
    say(install_plugin(st["claude"]))
    pok = plugin_ok(st["claude"])
    if pok is False:
        say("PLUGIN_MISSING: the EA plugin did not install. Claude: tell the person to type exactly  /plugin install ea@ea-os  in this chat")
        say("(after  /plugin marketplace add ~/EA/ea-os  if it asks), then run this script again. Setup is not finished without it.")
        return 5
    if pok is None:
        say("EA plugin switched on in settings; the setup check confirms it at the next Claude start.")
    say(install_vitals(st["claude"]))
    if done: say(install_autosync())
    vitals_signin(done)
    for p in done:   # setup doctor: fixes what it can, tells the team the rest
        d = run([PY, p / ".ea" / "ea_sync.py", "doctor", "--fix"], cwd=p, timeout=300).stdout.strip()
        if d: say(f"\n{p.name}: {d}")

    say("")
    say("YOU'RE READY ✅" if done else "Set up ✅. No client project is shared with you yet (ask Ketan); the team board works already.")
    for p in done:
        out = ea_sync(git, p, "sync").stdout.strip()   # first sync: latest + "Your tasks" + NEXT
        say(f"\n— {p.name.replace('ea-client-', '').replace('-', ' ').title()}  ({p})")
        say(out or "(no tasks for you here yet)")
    say("\nEvery day: open Claude in your client folder (Code tab → choose the folder) and just talk. It saves by itself.")
    (EA / "setup-log.txt").write_text("\n".join(LOG) + "\n", encoding="utf-8")
    return 0

if __name__ == "__main__":
    try: sys.exit(main())
    except KeyboardInterrupt: sys.exit(130)
