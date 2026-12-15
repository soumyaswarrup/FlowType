# FlowType 🎙️ — talk instead of typing (Windows · macOS · Linux)

Hold a key, speak, and your words are typed into **any app** on Windows, macOS or Linux: WhatsApp Web, Gmail, Outlook, Word, Slack, ChatGPT, Claude…
Speech recognition runs **offline on your PC** (OpenAI Whisper via faster-whisper). Free, no account needed.

[Download and setup guide](https://flowtype-studio.vercel.app/download.html) · [Windows x64 preview](https://github.com/soumyaswarrup/FlowType/releases/download/v1.6.0-preview.1/FlowType-Setup.exe) · [Apple silicon preview](https://github.com/soumyaswarrup/FlowType/releases/download/v1.6.0-preview.1/FlowType-macOS-arm64.zip) · [Web studio](https://flowtype-studio.vercel.app/)

The desktop preview is unsigned on Windows and ad-hoc signed without Apple notarization on Mac. Web studio uses browser speech recognition, which may send audio to the browser provider.

## Desktop preview

Open the orange F in the Windows tray or Mac menu bar. **Open dictation pad** records into an editable draft. Stop recording and choose **Copy draft** when ready. This button bypasses automatic paste, sending, saved history and online cleanup. The regular global shortcuts still type in the focused app.

Preview builds are available as artifacts on successful desktop preview runs in GitHub Actions. Windows uses the per-user setup executable. For Apple silicon, unzip the matching arm64 package and move FlowType.app to Applications. The Mac preview is ad-hoc signed and has no Apple notarization. If macOS blocks the preview, use the source instructions below. Grant FlowType microphone access for speech, plus Accessibility and Input Monitoring for system shortcuts. Mac app data lives in ~/Library/Application Support/FlowType.

To build on macOS with Python 3.12, install the packages in requirements.txt and PyInstaller, then run `bash scripts/macos/build.sh` on the target architecture.

## Try these offline commands

| Say | Result |
| --- | --- |
| Literal text send it | Types “send it” without pressing Enter |
| Checklist call Rahul next item book tickets | Two Markdown checkboxes |
| Bullet list pricing next item timeline | Two bullet points |
| Numbered list draft next item review | Two numbered lines |

Start with the command and say **next item** between entries. These commands use the local transcript directly, skip AI and grammar services, and suppress auto-send. They require voice commands to be enabled. Literal mode preserves punctuation supplied by the speech model.

Choose **Open history** from the tray to search the latest 500 saved entries by app or text. Select a result, switch between original and final wording, then choose **Copy text**. Refresh to include new dictations. Older entries may already contain punctuation edits. The display limit does not delete older records. Manage storage in **Settings → Privacy**.

## ⬇️ Install — pick one

### Windows stable release installer
1. Go to **[Releases](../../releases/latest)** and download **`FlowType-Setup.exe`**.
2. Run it and click through the usual installer: *Next → Install → Finish*. It adds FlowType to the Start menu (plus a Desktop icon and start-at-sign-in if you tick those), and starts it.
   - If Windows says *"Windows protected your PC"*, use the source installation instructions below or Web studio.
3. The first launch downloads the speech model (~500 MB), so wait a few minutes before your first try.
4. To uninstall: **Settings → Apps → FlowType → Uninstall**.

No admin rights needed. The installer shows the [privacy policy](PRIVACY.md) before installing. Windows builds are built automatically from this repository by GitHub Actions; code signing is being set up with SignPath Foundation (see [Code signing policy](#code-signing-policy)).

Prefer no installer? Download **`FlowType-Windows.zip`** instead, unzip it and double-click `FlowType.exe`.

<details>
<summary>Windows: run from the source code (for developers)</summary>

1. Click **Code → Download ZIP** (and unzip) or `git clone https://github.com/soumyaswarrup/FlowType.git`.
2. Double-click **`scripts\windows\setup.bat`**. It finds or installs Python, installs the packages and the speech model, adds shortcuts and starts FlowType (about 5 minutes; details in `setup.log`).
3. Afterwards start it from the **FlowType** Desktop icon. Keep the folder where it is, because the shortcuts point to it.

| Script (`scripts/windows/`) | What it does |
|---|---|
| `setup.bat` | One-time install from source |
| `FlowType.bat` | Start / restart FlowType |
| `start-debug.bat` | Run with a console window to see errors |
| `build-exe.bat` | Build `FlowType.exe` yourself (PyInstaller) |
| `FlowType-installer.iss` | Inno Setup script for `FlowType-Setup.exe` |
| `enable-gpu.bat` | Optional: use an NVIDIA GPU for faster text |
| `remove-from-startup.bat` | Stop FlowType starting with Windows |
</details>

### Windows: if your laptop blocks .exe and .bat files (work laptops)
1. Install **Python 3.12** from the **Microsoft Store** (search "Python 3.12" → Get).
2. Download this project (**Code → Download ZIP**) and unzip it.
3. Double-click **`install.pyw`**. It installs everything and adds a **FlowType** shortcut to your desktop and Start menu.
4. Start FlowType from that shortcut (or double-click **`FlowType.pyw`**).

Check with your IT team first if your company has rules about installing software.

### macOS and Linux
1. Get the code: green **Code** button → **Download ZIP** (then unzip), or `git clone https://github.com/soumyaswarrup/FlowType.git`.
2. Open a terminal in that folder and run:
   ```bash
   bash setup.sh
   ```
   It checks Python 3.10+ (with Tk), installs the packages and the speech model (~500 MB), sets FlowType to start at login, and starts it.
   - **Mac:** if Python is missing, run `brew install python@3.12 python-tk@3.12` (or use the python.org installer).
   - **Linux:** setup installs `libportaudio2`, `xclip` and `xdotool` if they're missing (it asks for your password).
3. **Mac only: allow permissions.** Open System Settings → Privacy & Security and allow **Microphone**, **Accessibility** and **Input Monitoring** for Terminal / Python. Then restart FlowType with `bash flowtype.sh`.
4. Use it: **hold `Ctrl + Option`** (Mac) or **`Ctrl + Alt`** (Linux), speak, release. On a Mac, text is pasted with ⌘V and emails are sent with ⌘↩.

| | Windows | macOS | Linux |
|---|---|---|---|
| Install | `FlowType-Setup.exe` | `bash setup.sh` | `bash setup.sh` |
| Start / restart | Start menu → FlowType | `bash flowtype.sh` | `bash flowtype.sh` |
| Dictate | hold Ctrl+Alt | hold Ctrl+Option | hold Ctrl+Alt |
| Command mode | hold Ctrl+Alt+Shift | hold Ctrl+Option+Shift | hold Ctrl+Alt+Shift |
| Settings menu | tray icon (^ next to clock) | menu-bar icon | tray icon* |
| NVIDIA GPU | ✅ (source install: `enable-gpu.bat`) | — (CPU; Apple Silicon is fast) | ✅ with CUDA installed |

\*Linux notes: needs an **X11 session** for global hotkeys and typing (on Wayland they only work in X11/XWayland apps, so pick "Ubuntu on Xorg" or similar at login). On GNOME, the tray icon needs the *AppIndicator* extension; everything else works without it.

**Testing:** every push runs an install + self-test on Windows, macOS and Linux (GitHub Actions). The macOS version hasn't been tried by hand on a real Mac yet, so please open an issue if something doesn't work.

## 🗣️ How to use
| Do this | What happens |
|---|---|
| **Hold `Ctrl + Alt`**, speak, release | Your words are typed where the cursor is (you see them live while you talk) |
| **`Ctrl + Shift + Space`** | Hands-free: press once to start, again to stop |
| End with **"send it"** / "send it now" / "forward it" / "… Send." | Types the message **and sends it** (Enter; Ctrl+Enter in Gmail/Outlook) |
| Say **"new line"** / **"new paragraph"** | Line / paragraph break |
| Say **"scratch that"** | Deletes the sentence you just said |
| Say **"insert my signature"** | Pastes a saved snippet (see below) |
| Select text, **hold `Ctrl + Alt + Shift`**, say *"make this more formal"* | **Command mode** — rewrites the selection (needs an AI, see below) |
| Select a word, press **`Ctrl + Alt + D`** | Teaches FlowType that word / correction |
| Say **"undo that"** | Undoes what was just typed (Ctrl+Z) |
| Press **`Ctrl + Alt + V`** | Pastes your last dictation again (e.g. after it went to the wrong window) |
| Select text, press **`Ctrl + Alt + R`** | Reads it aloud (press again to stop) |
| Hold a **mouse side button** or **foot pedal** | Same as holding Ctrl + Alt (turn on in Settings) |

Filler words (um, uh) are removed automatically.

## ✨ Features

### 1. Command mode — edit by voice
Select any text, **hold `Ctrl + Alt + Shift`** and say what to do: *"make this more formal"*, *"shorten this"*, *"turn this into bullet points"*, *"translate to Hindi"*, *"reply to this politely"*. The selection is replaced with the result (Ctrl+Z undoes it).
With nothing selected, it writes new text: *"write a two-line thank-you note to Rahul"*.
The mic dot turns **amber** in command mode.

Command mode needs an AI. Pick one in the tray menu → **Command mode AI**:
- **Ollama (free, private, on your PC)**: install from [ollama.com](https://ollama.com), then run `ollama pull llama3.2`.
- **Groq (free API key)**: get a key at [console.groq.com/keys](https://console.groq.com/keys).
- **Claude (Anthropic API key)**: get a key at [console.anthropic.com](https://console.anthropic.com).
With Groq or Claude, the selected text and your instruction are sent to that service.

### 2. Voice snippets
Say **"insert my signature"** (or "paste my email address", etc.) and saved text is pasted. Open **Snippets → New snippet**, enter the spoken name and a multiline reply, then click **Apply → Save changes**. Search by name or content to edit an existing reply. You can also edit `config.json`:
```json
"snippets": {
  "signature": "Best regards,\nSoumya Swarup Sahoo",
  "email address": "you@example.com",
  "intro": "Thanks for reaching out! ..."
}
```

### 3. Learns your words
If a name or term comes out wrong (e.g. *seem* instead of **SIEM**), fix it in the text, **select the correct word** and press **`Ctrl + Alt + D`**.
FlowType remembers the spelling and auto-corrects it from then on ("Learned: seem → SIEM"). Selecting any word and pressing `Ctrl + Alt + D` also adds it to your vocabulary, which helps recognition.

### 4. Choose your tone
Right-click the orange F → **Tone** and pick how you want to sound. Everything you dictate is written that way:

| Tone | What you get | Example: *"hey I'm gonna send u the report asap, thanks"* |
|---|---|---|
| **Auto** (default) | Matches the app: casual in chats, professional in email & docs, code in editors | depends on the app |
| **Casual** | Contractions, relaxed, no stiff full stop | Hey I'm gonna send u the report asap, thanks |
| **Professional** | No slang or contractions, full sentences | Hello, I am going to send you the report as soon as possible, thank you. |
| **Code** | No capitals/full stops; *"dot"*, *"dash dash"*, *"slash"*, *"open paren"* become symbols | *"python main dot py dash dash help"* → `python main.py --help` |
| **As spoken** | Just your words cleaned of um/uh, no grammar changes | Hey I'm gonna send u the report asap, thanks. |

The pill shows your current tone while you talk (e.g. "Listening · Professional"). Email layout in Gmail/Outlook still applies in any tone.

### 5. Uses your NVIDIA GPU automatically
If your PC has an NVIDIA graphics card, FlowType uses it and text appears several times faster. Running from source? Double-click **`scripts\windows\enable-gpu.bat`** once to install the GPU libraries. The tray menu shows **Ready (GPU)** or **Ready (CPU)**.

### 6. Live preview
While you hold the key, the words you're saying appear in the on-screen pill as you speak, so you know it's hearing you right.

### 7. Meeting notes
Tray menu → **Start meeting notes**, let it run through the meeting (up to 3 hours), then **Stop meeting notes**. You get a Markdown file in `Documents\FlowType` with a timestamped transcript. With an AI turned on (Command mode AI), it also writes a **summary, key points, decisions and action items** at the top.
Tell people in the meeting that you're recording.

### 8. Transcribe audio and video files
Tray menu → **Transcribe an audio / video file…** and pick an mp3, m4a, wav, mp4, mkv, mov, webm… A timestamped `… - transcript.txt` is saved next to it. Everything runs on your computer.

### 9. Speed vs accuracy
Tray menu → **Speed**: **Fast** (base.en), **Balanced** (small.en, default) or **Most accurate** (large-v3-turbo, best with an NVIDIA GPU). It switches in the background; a new model downloads once.

### 10. Spoken punctuation
Turn on in Settings, then say *"comma"*, *"full stop"*, *"question mark"*, *"exclamation mark"*, *"colon"*, *"open quote … close quote"*, *"new line"*, *"new paragraph"*:
*"hi comma how are you question mark"* → **Hi, how are you?**

### 11. Weekly stats
The tray menu shows how many words you dictated this week and roughly how much typing time that saved.

### 12. Pauses in sensitive apps
FlowType won't listen while a password manager or banking window is in front (1Password, Bitwarden, KeePass, LastPass, net banking…). Edit the list in Settings → **Privacy**.

### 13. Automatic updates
FlowType checks GitHub for a new version once a day. When there is one, the tray menu shows **Update to FlowType x.y.z**: one click downloads the installer, updates and restarts. Turn off in Settings → Privacy.

### ✍️ Grammar check (optional, off by default)
Tray menu → **Grammar**:
- **Online**: uses the free [LanguageTool](https://languagetool.org) service, so the **dictated text is sent to LanguageTool** (see the [privacy policy](PRIVACY.md)).
- **Offline**: runs LanguageTool **on your computer**, nothing leaves it. Needs Java 17+ (free from [adoptium.net](https://adoptium.net)); the first time it downloads LanguageTool (about 250 MB).

Clear mistakes are fixed before typing (*"I has completed"* → *"I have completed"*). When there's more than one possible fix, a small popup suggests it instead of guessing.

### ⚙️ Settings
Click the orange F next to the clock (on Windows: the **^** arrow → click the mic) → **Open FlowType…**. Home shows seven days of local usage, the hold shortcut and three recent entries. Copy a full entry or search history. Words per minute counts final output words divided by total recorded minutes for timed entries, so snippet expansions can raise the figure.

Choose **Auto** under **Dictation → Tone** to use **Styles**. Preview a sentence and choose Formal, Casual or Plain separately for personal chats, work chats (Slack, Teams, Google Chat, LinkedIn messaging), email, documents and other apps. Detection uses window titles. Code editors keep their own formatting.

Use the sidebar to open Dictation, Styles, Shortcuts, Snippets, Dictionary, Privacy, About or your dictation history.

## 🛠️ For developers
Python app (`platform_support.py` = everything that differs between Windows / macOS / Linux; `flowtype.py` = tray app, hotkeys, recording, overlay, command mode; `textproc.py` = clean-up, "send it", grammar, email layout, snippets, tone per app, AI calls).
Publishing a release on GitHub (e.g. `v1.0.1`) makes GitHub Actions build the exe and attach `FlowType-Windows.zip` to it automatically.

## 🔒 Privacy
Full details: **[Privacy policy](PRIVACY.md)**.

- Voice → text happens **locally**; audio never leaves your PC.
- Grammar check (off by default) sends the **text** to LanguageTool when you turn it on.
- Command mode with Groq/Claude sends the selected text + instruction to that AI; with Ollama everything stays on your PC.
- History is saved only on your PC (`%APPDATA%\FlowType\history.jsonl`).

## Code signing policy
Windows releases are being prepared for free code signing provided by [SignPath.io](https://about.signpath.io/), certificate by [SignPath Foundation](https://signpath.org/) (application in progress; until it is approved, Windows shows a "Windows protected your PC" notice).

- **Committers and reviewers:** [Soumya Swarup Sahoo (@soumyaswarrup)](https://github.com/soumyaswarrup)
- **Approvers:** [Soumya Swarup Sahoo (@soumyaswarrup)](https://github.com/soumyaswarrup)
- Every release is built automatically by GitHub Actions from this repository and each signing request is approved manually.
- **Privacy:** this program will not transfer any information to other networked systems unless specifically requested by the user or the person installing or operating it. See the [privacy policy](PRIVACY.md) for exactly what the optional grammar check and command mode send.

## License
MIT
