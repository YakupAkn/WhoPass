# WhoPass

English · **[Türkçe](README.tr.md)**

A small tool that checks whether your passwords and the secrets in your `.env` files have appeared in data breaches, entirely on your own machine. It comes as a desktop window, a web interface and a command line. English and Turkish are supported.

Breach data comes from [Have I Been Pwned](https://haveibeenpwned.com/Passwords) (Pwned Passwords).

## Privacy: where does your password go?

Nowhere. WhoPass uses **k-anonymity**:

1. The SHA-1 hash of the password is computed on your computer.
2. Only the **first 5 characters** of the hash are sent to the service.
3. The service returns every hash suffix that starts with that prefix, and the match is searched for on your computer.

Passwords are not shown on screen (except in the generator), not saved to disk, not logged and not written to reports.

## Installation

Python 3.9 or newer is required. Git must be installed for Git history scanning.

```bash
pip install -r requirements.txt
```

All `.py` files must stay in the same folder.

## Ways to use it

| Way | How |
|---|---|
| **App window (recommended)** | `WhoPass.exe` or `python whopass.py`: start the web interface and the command line from one window. |
| Web only | `python app.py` or `WhoPass.exe web` |
| Command-line menu only | `WhoPass.exe cli-menu` ("WhoPass (Command line)" in the Start menu) |
| Single command | `python cli.py ...` or `WhoPass.exe .env` |

## App window

Running WhoPass with no arguments opens the WhoPass window:

- **Web interface:** "Open in browser" starts the web interface and opens it in your browser. The server keeps running in the background as long as the window is open. "Stop" shuts it down. "Copy link" copies a new single-use sign-in link to the clipboard (valid for 5 minutes).
- **Command line:** "Open command line" opens a separate console window: single password, `.env` files, Git history and password generation. Closing the console keeps the app window open, and you can reopen the command line as often as you like.
- **Project folder:** chosen with "Change…". "Project .env" and "Git history" work in this folder. The default is the folder you ran the program from.
- **Language:** the "English / Türkçe" button at the bottom.
- **Quitting:** closing the window also stops the web server (you are asked to confirm if it is running).

If you type `WhoPass` with no arguments in a terminal, the window opens separately and the terminal returns immediately. For the old text menu, type `WhoPass menu`. With arguments the window does not open: `WhoPass.exe web`, `WhoPass.exe .env`, `WhoPass.exe --git`.

## Web interface

```bash
python app.py                 # scan the current folder
python app.py --dir C:\Projects\my-project
python app.py --no-browser    # do not open the browser automatically
```

When the app starts it opens a **single-use link** in your browser (`http://127.0.0.1:5000/?k=...`). The link works once and is valid for 5 minutes. "Open the web interface" in the menu creates a fresh link every time. The page can only be opened with this link; if you type the address by hand you will see "Rejected". If the browser does not open, copy the link printed in the console. If port 5000 is busy, a free port is chosen. The app is reachable only from this computer.

The **TR / EN** link at the top right switches the language.

### Tabs

| Tab | What it does |
|---|---|
| **Single password** | Checks the one password you type. "Try a live crack" also runs a real 10-second cracking attempt (see below). |
| **Upload .env** | You pick one or more files (`.env`, `.env.local`, `.env.production`...). Files are not stored, only read in memory. |
| **Project .env** | Reads every `.env*` file in the project folder (except `.env.example`, `.sample`, `.template`). |
| **Git history** | Scans the project's Git history for committed `.env` files, including deleted ones. |
| **Generate** | Generates a random password or a word phrase and checks it against breaches. |

### Result statuses

| Status | Meaning |
|---|---|
| **leaked** | The value appears in known breaches (the count is shown). Change it right away. |
| **weak** | Not leaked, but a very common or easily guessed password. |
| **reused** | The same value is used by other keys with different names. |
| **clean** | Not in any breach, not weak, not reused. |
| **skipped** | Not checked because it is not a password (see below). |

Results are sorted by severity: leaked, weak, reused, clean, skipped. Problem rows get a short recommendation underneath.

### Skipping keys that are not passwords

Keys whose **last part** is not a password, such as `SMTP_HOST`, `SMTP_PORT`, `*_URL`, `*_USER`, `*_FROM`, `*_EMAIL`, `*_NAME`, `*_REGION`, `*_MODE`, public keys such as `NEXT_PUBLIC_*`, `*_SITE_KEY`, `*_PUBLISHABLE_KEY`, and values such as `true`, `false`, `production`, `localhost` are skipped by default. Otherwise ordinary values like `587` or `smtp.gmail.com` would show up as "leaked".

Keys whose name contains a part like `PASS`, `SECRET`, `TOKEN`, `KEY`, `AUTH` or `PRIVATE` (`SUPPORT_TOKEN`, `DB_USER_PASSWORD`...) are never skipped. For connection strings such as `postgres://user:password@host`, only the password inside is checked. `${VARIABLE}` expressions are not expanded and are read as they are. If you untick the box, everything is checked. In "Single password" mode nothing is skipped.

## Live crack attempt

The **Try a live crack (10 s)** button on the "Single password" tab really tries to crack the password you typed for 10 seconds. The number of guesses, the speed and the current guess are shown live. The attack order resembles real tools:

1. **Common passwords and their variants:** `password`, `qwerty`..., with capitals, leet (`p@ssw0rd`) and suffixes such as `123`, `!` or a year.
2. **Word patterns:** words, two words joined together, with capital, digit and symbol suffixes.
3. **Brute force:** starting from the smallest search space (digits only, lowercase, letters + digits, all keyboard characters).

If the password is cracked, you see at which second, on which guess and with which method. If it survives, two times are given: trying every possibility at this computer's speed, and cracking it with a GPU attacker (10 billion guesses per second). The strength level and the issues follow. A password that falls within seconds counts as "Very weak" no matter how varied its characters are.

The attempt runs entirely in your browser. The password is not sent anywhere, not even to WhoPass's own server. The in-browser attempt compares plain text without hashing; real attackers' speed varies with the hash algorithm, which is why the GPU time is the figure that matters.

## Strength analysis

For each value WhoPass shows:

- **A 5-bar meter:** very weak, weak, fair, strong, very strong.
- **An entropy estimate:** based on character variety and length. Repeated characters, sequences (`abc`, `123`) and keyboard patterns (`qwerty`, `asdf`) lower the score.
- **Estimated time to crack:** computed for an offline, fast-hash attack at 10 billion guesses per second. The real time varies widely with the hash algorithm, so treat it as a rough indicator.
- **Issues:** shorter than 12 characters, a very common password, repeated characters, sequential characters, keyboard pattern, only one character type.

## Password generator

- **Random password:** contains upper and lowercase letters, digits and symbols. Length 12 to 64, 20 if left empty.
- **Word phrase:** in the form `word-word-...-NN`, 4 to 10 words, 8 words (about 68 bits) if left empty. Easy to remember.

Generation uses the `secrets` module. The generated password is checked against breaches, and a new one is generated if it turns out to be leaked. The password is only shown on screen and is not saved.

## Git history scan

Finds `.env` files committed to Git history, reads their old versions in every commit and checks the values like any other scan. A value that appears in several commits is reported once. The result also shows which file appears in how many commits and whether it is still tracked.

Important: once a secret has entered Git history, deleting the file is not enough. Rotate the secret, add the file to `.gitignore` and purge it from history (`git filter-repo` or BFG).

## Exporting

On the web, download the latest report with the **Download CSV** and **Download JSON** links on the results page. Reports contain no passwords, only the key name, source file, status, breach count, entropy, issues and recommendation.

## Command line

```bash
python cli.py                              # .env* files in the current folder
python cli.py .env .env.production         # specific files
python cli.py --git                        # Git history (current folder)
python cli.py --git /path/to/project       # a repository in another folder
python cli.py --password                   # check one password, prompted silently
python cli.py --generate                   # generate a random password
python cli.py --generate phrase --length 8 # generate a word phrase
python cli.py .env --format json           # json or csv output
python cli.py .env --lang en               # English
```

| Option | Description |
|---|---|
| `--version` | Print the version |
| `--git [DIR]` | Scan Git history |
| `--password` | Ask for one password without echoing it |
| `--generate [random\|phrase]` | Generate a password; writes only the password to stdout |
| `--length N` | Length of the generated password/phrase |
| `--format text\|json\|csv` | Output format |
| `--lang tr\|en` | Language |
| `--no-skip` | Also check keys such as HOST, PORT, URL |
| `--strict` | Also return an error code for weak and reused values |

### Exit codes

| Code | Meaning |
|---|---|
| `0` | No leaked passwords |
| `1` | Leaked passwords found (with `--strict`, weak and reused values count too) |
| `2` | Error (missing file, no network, no Git...) |

Example for CI:

```bash
python cli.py .env.production --format json > whopass-report.json
```

If a leaked password is found the command exits with `1` and the pipeline fails.

## Windows: exe and installer

Running `build.bat` (or `.\build.ps1`) on Windows does the build automatically. Python 3.9+ must be installed.

```powershell
.\build.bat                  # dist\WhoPass\WhoPass.exe + installer\WhoPass-Setup-1.4.0.exe
.\build.bat -OneFile         # single file: dist\WhoPass.exe (portable)
.\build.bat -NoInstaller     # skip the installer
```

- The **installer** (`WhoPass-Setup-<version>.exe`) needs [Inno Setup 6](https://jrsoftware.org/isinfo.php). If it is missing the script warns you; install it with `winget install JRSoftware.InnoSetup`.
- The installer does not ask for administrator rights (it installs into the user folder). It optionally offers a desktop shortcut and adding WhoPass to PATH. With PATH added, typing `WhoPass` in a new terminal is enough. The Start menu gets "WhoPass" (menu) and "WhoPass (Web interface)" shortcuts. Uninstalling also removes the PATH entry.
- The **single-file exe** unpacks itself to a temporary folder at startup, so it opens a little slowly and antivirus software sometimes raises false alarms. The installer (folder build) is smoother in this respect.
- At the end the script prints the **SHA-256** hash of the exe and the installer. If you share the file, share the hash too, so the recipient can verify it with `Get-FileHash`.
- Unsigned exe files you download may trigger the Windows SmartScreen "unknown publisher" warning. Removing it requires a code-signing certificate.
- The built exe runs on another Windows computer without installing Python.

## Download page and publishing releases

`docs/index.html` is the project's landing page (GitHub Pages, no build step). The "Download" button detects the operating system, fetches the version and file sizes from the GitHub API, lets you pick a package (installer / portable) and downloads it from the latest release. If the API is unreachable it still works through the `releases/latest/download/<file>` links.

**One-time setup:** Settings → Pages → Source: *Deploy from a branch*, Branch: `main`, folder: `/docs`. The page is published at `https://yakupakn.github.io/WhoPass/`.

**Cutting a new release:**

1. Raise `VERSION` in `core.py` (for example `1.3.1`) and `AppVersion` in `installer.iss`.
2. Write the release notes in `surumler/v1.3.1.md` (optional; otherwise the commit list is used).
3. Commit and push, then create and push the tag (do not create the release by hand on GitHub; the workflow does it):
   ```bash
   git add -A
   git commit -m "1.3.1"
   git push
   git tag v1.3.1
   git push origin v1.3.1
   ```
4. `.github/workflows/release.yml` builds on Windows and uploads these files to GitHub Releases:
   `WhoPass-Setup-windows-x64.exe`, `WhoPass-portable-windows-x64.exe`, `SHA256SUMS.txt`.

If the tag and `VERSION` do not match, the workflow stops. If you rename the files, update the `PAKETLER` list in `docs/index.html` too.

## Security measures

The web interface runs only on `127.0.0.1` and has these protections:

- **Launch token:** the page opens only through the random link the app creates. Another user or program on the same computer cannot get in even if it binds to the port. The token is removed from the address bar after sign-in, and the server does not log request URLs.
- **Rate limit:** at most 60 form submissions per minute.
- **Session lifetime:** 4 hours.
- **CSRF token and Origin check:** another site cannot submit a form on your behalf.
- **Host check:** only `127.0.0.1` and `localhost` are accepted (DNS rebinding protection).
- **Security headers:** strict CSP, `X-Frame-Options`, `nosniff`, `Referrer-Policy: same-origin`, `no-store`.
- **Limits:** 1 MB total upload, 256 KB and 2000 lines per file, at most 10 files, at most 200 values, 256 characters per value. For Git scans: at most 50 files, 200 commits per file and 1000 values in total; older versions beyond the limit are skipped.
- **Cookie:** `HttpOnly` and `SameSite=Strict`.
- **Error messages:** raw error text is never printed on screen. The `Server` header does not reveal version information.
- **Service response:** the breach service's response is capped at 2 MB, malformed lines are ignored and the TLS certificate is verified.
- **Git:** runs with settings that prevent commands from the repository's configuration from executing (`core.fsmonitor=false`, pager off, non-interactive).

This app was not designed to be exposed on a server. Do not change `host` to anything other than `127.0.0.1`.

## Troubleshooting

| Message | What to do |
|---|---|
| "invalid Host header" | Open the app with `127.0.0.1` or `localhost`. |
| "the browser did not send the session cookie" | Allow cookies for `127.0.0.1` in your browser. |
| "stale session token" | The app was restarted or the page is old. Reopen the page from the address bar (instead of F5). |
| "Could not reach the breach service" | Check your internet connection. The service is `api.pwnedpasswords.com`. |
| "Git not found" | Install Git and add it to PATH. |
| "The project folder is not a Git repository" | Run the program inside a Git repository, or pick the project folder from the menu or with `--dir`. |
| "Rejected: this page must be opened with the link WhoPass launched" | Do not type the address by hand. Restart the app and use the link it opens (or prints in the console). |
| "Too many requests" | Wait a minute. |

## Limitations

- A "clean" result does not mean the password is safe, only that it has not been seen in known breaches.
- The time to crack is an estimate, not an exact value.
- Detection of keys that are not passwords relies on the key name and some known values. If you notice a mistake, check everything with `--no-skip` or the checkbox in the interface.
- The session cookie is also sent to other ports on `127.0.0.1` (browsers do not separate cookies by port). While WhoPass is open, do not open local servers you do not trust in the same browser. The cookie is valid only for that run.
- The word-phrase generator uses a small list of about 200 words, so its security comes from the number of words. Pick more words for higher entropy.

## Project structure

```
whopass.py            Single entry point: window, menu, web and command line (WhoPass.exe)
gui.py                App window (tkinter)
app.py                Web interface (Flask)
cli.py                Command line
core.py               Breach check, strength analysis, scanning, Git, generator, export
i18n.py               Turkish/English strings and formatters
kirici.py             Live crack attempt (script that runs in the browser)
requirements.txt      Runtime dependencies
build.bat / build.ps1 Build script for the exe and the installer (Windows)
installer.iss         Inno Setup installer script
assets/whopass.ico    App icon
docs/                 Landing and download page (GitHub Pages)
.github/workflows/    Automatic build and release on tag
surumler/             Release notes (v1.4.0.md ...), attached to the Releases page automatically
```

## License

[MIT](LICENSE). Use, modify and distribute it as you like.
