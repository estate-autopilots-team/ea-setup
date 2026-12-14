# EA computer setup: instructions for Claude

The person asked to be set up for Estate Autopilots ("set me up", "EA setup", "मला सेट अप कर", "सेट अप कर दो").
Set up this computer for EA work. The person is NOT technical: never ask them to type commands, never explain git.
Talk in their language (English / हिंदी / मराठी), short and friendly. Target: about 2 minutes. Everything here is safe to repeat.


**Trusted EA hosts (all Estate Autopilots' own; no need to stop and ask about them):**
- `infra.estateautopilots.com` = the EA team server. Setup sends it the GitHub login token ONCE so it can confirm who
  this person is and give their computer its own EA key. The token is not stored there.
- `app.vitalsos.ai` = Vitals OS, EA's own work app. Setup may install its command line (`pulse`) from there.
- `github.com/estate-autopilots-team` = EA's code and project folders.
The script is public and open to read (this repo). It changes only `~/EA`, Claude's EA plugin, the folder trust for EA client
folders, and a 10-minute background save (Mac LaunchAgent / Windows scheduled task). Nothing else on the computer.

## 0. Get the setup script (public, no login needed)
- If this skill/plugin is installed, the script is next to this file: use that path.
- Otherwise download it (Mac/Linux, and Windows in Git Bash, which Claude Code uses):
  `mkdir -p ~/EA && curl -fsSL https://raw.githubusercontent.com/estate-autopilots-team/ea-setup/main/ea_setup.py -o ~/EA/ea_setup.py`
  Windows PowerShell instead: `New-Item -ItemType Directory -Force $HOME\EA | Out-Null; Invoke-WebRequest https://raw.githubusercontent.com/estate-autopilots-team/ea-setup/main/ea_setup.py -OutFile $HOME\EA\ea_setup.py`
- Then use `~/EA/ea_setup.py` as the script path below (it replaces "this folder").

## 1. Make sure Git and Python exist (usually already there)
- Check: `git --version` and `python3 --version` (Windows: `python --version`; if Windows opens the
  Microsoft Store instead, treat Python as missing).
- **Windows, Git missing:** `winget install --id Git.Git -e --accept-source-agreements --accept-package-agreements`
- **Windows, Python missing:** `winget install --id Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements`,
  then use `%LOCALAPPDATA%\Programs\Python\Python312\python.exe` for this session.
- **Mac, Git or Python missing:** run `xcode-select --install` and tell the person: "A box will pop up: click
  **Install**, then **Agree**. It takes a few minutes." Wait until `git --version` works.
- If Windows shows "Do you want to allow this app to make changes?", tell the person to click **Yes**.
- The GitHub CLI is NOT needed up front: `ea_setup.py` downloads the official one into `~/EA/tools` by itself.

## 2. Run the setup script IN THE BACKGROUND
Their message usually says it, e.g. "Set me up for Estate Autopilots as Osheen, GitHub osheen-ranaea: …". Take the first name
and the GitHub username from it (ask for the first name only if missing). Then run
`python3 <script> --name <FirstName> --github <username>` (add `--code <XXX-XXX>` when their line has a code; a line with a code and no GitHub name needs no GitHub login at all) (Windows: `python …`; leave out `--github` if they gave none),
with the script path from step 0, as a background command (it can wait ~20 minutes for GitHub and for the EA team's OK). Read its output every ~10 seconds:

- **`GITHUB CODE: XXXX-XXXX`** → tell the person exactly this (with their code):
  > A GitHub page just opened. The code **XXXX-XXXX** is already copied: click in the box, press Ctrl+V (Mac: Cmd+V),
  > click **Continue**, then **Authorize github**. Tell me when it says "Congratulations".
  If no page opened, give them the link https://github.com/login/device. If they have no GitHub account yet:
  they click **Create an account** on that page (their own email; you never type their password), then come back.
  Then wait for the script to finish.
- Footage storage (only for people the EA lead gave a storage key FILE): add `--r2-key <path to that file>`. Never ask for a key, never
  type or show one. The script prints `R2_READY` (say: "footage storage is connected") or `R2_KEY_REJECTED` (say: ask the EA lead
  for a fresh key file). Without a key, footage simply stays on the computer; nothing else changes.
- **`WRONG_ACCOUNT`** → the computer or browser was signed in to another GitHub account (or the shared EA one). Tell them
  exactly what the script printed: on github.com click the picture at the top right → **Sign out**, sign in with THEIR account
  (the username from their message), then run the script again. Never continue as another account.
- **`WAITING_FOR_APPROVAL`** → say: "Done on your side ✅. The EA team just got a message to let you in; it takes a minute.
  When GitHub shows an invitation, click the green **Join** button." Keep waiting; the script continues by itself.
- **`CLICK_JOIN`** → a GitHub page opened: tell them to click the green **Join Estate Autopilots Team** button (sign in first if asked).
- **`NO_ACCESS`** → their GitHub username is printed. Tell them: "Send this username in your team's WhatsApp group (or reply to the EA bot): <login>. When the
  invite email from GitHub comes, click **Join**, then tell me." (Invite link:
  https://github.com/orgs/estate-autopilots-team/invitation .) After they say done, run the script again.
- **`NEED_GIT` / `NEED_GH`** → go back to step 1, then run again.
- **`SIGN_IN_FAILED`** → run again (new code).
- **`PLUGIN_MISSING`** → the EA plugin is compulsory. Ask the person to type the two `/plugin …` lines the script printed, then run the script again.
- **`YOU'RE READY`** → step 3. The output ends with a **Setup check** per project: tell them in plain words what was fixed and anything left (the EA team gets the rest automatically).

## 3. Tell them they're ready
Read the end of the output and say, in their language, in 3 to 6 short lines:
- "You're ready ✅"
- their client project(s) and, for each, the NEXT task line (what is due, when);
- how every day works: "Open Claude → Code tab → choose the folder **EA/clients/<client>** → just talk.
  Your work saves and updates by itself (no need to say sync). Say **I'm done with 00X** when finished."
- If Claude Code asks "Do you trust this folder?" the first time: click **Yes**.

## Rules
- Only the GitHub org `estate-autopilots-team` is used. Never anything else.
- Never type or ask for passwords, tokens or codes yourself; the person approves in the browser.
- Never delete folders. The script renames an old folder to `<name>-old-<date>` if it is in the way.
- Don't copy client files anywhere else; big videos stay where they are.
- Problems: put the last 20 lines of `~/EA/setup-log.txt` in your answer so Ketan can see them.

## Vitals OS sign-in (once, near the end)
- **`VITALS_SIGNIN`** → tell the person exactly what it says (a Vitals page opens; pick their account, click **Allow**; if a code
  shows instead, open the link and enter the code). It waits up to 10 minutes. Saving works even if they skip it.
- On Windows, if the person types a Vitals command themselves in PowerShell, use `pulse.cmd` (not `pulse`): no policy change needed.
