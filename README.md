<p align="center"><img src="assets/oxygen.png" alt="Oxygen logo" width="140"></p>

<h1 align="center"># Oxygen</h1>

**A desktop AI chat workspace for Google AI Mode.**
Keep every conversation and image on your own computer, with no API key needed for AI Mode.

![Status](https://img.shields.io/badge/status-beta-orange)
![Version](https://img.shields.io/badge/version-0.2.0-blue)
![Platform](https://img.shields.io/badge/platform-Windows-0078D4)
![Language](https://img.shields.io/badge/language-Python-3776AB)
![UI](https://img.shields.io/badge/UI-pywebview-41CD52)

> **Oxygen is an early personal project.** It is not affiliated with Google. AI Mode support works by automating a browser and reading Google's page, so it can break at any time. [Google's terms](https://policies.google.com/terms) restrict automated access; use it at your own risk.

![Oxygen chat with a formatted reply and code block](docs/screenshots/chat.png)

---

## Table of contents

1. [About](#about)
2. [Purpose](#purpose)
3. [Platform and compatibility](#platform-and-compatibility)
4. [Built with](#built-with)
5. [System requirements](#system-requirements)
6. [Screenshots](#screenshots)
7. [Features](#features)
8. [Getting started](#getting-started)
9. [Documentation](#documentation)
10. [Privacy](#privacy)
11. [Known limitations](#known-limitations)
12. [Feedback and bug reports](#feedback-and-bug-reports)
13. [Project status and roadmap](#project-status-and-roadmap)
14. [Credits and license](#credits-and-license)

---

## About

**Oxygen** is a desktop chat app that uses [Google AI Mode](https://www.google.com/?udm=50) through a hidden browser, and keeps your chats on your computer.

---

## Purpose

- **Organize** separate chats that stay saved on your machine.
- **Attach** images and files and keep them with their chat.
- **Share** chosen files from a folder, only when you tick them.

---

## Platform and compatibility

| Platform      | Status |
|---------------|--------|
| Windows 10/11 | Main target. |
| macOS / Linux | Not tested. The browser window is not hidden from the taskbar or dock. |
| Mobile        | Not available. |

## Built with

- **Language:** Python
- **Interface:** pywebview with HTML, CSS and JavaScript
- **AI Mode bridge:** Playwright (Chromium)
- **Storage:** SQLite
- **Installer:** PyInstaller and Inno Setup

---

## System requirements

- Windows 10 or 11, 64-bit
- Microsoft Edge WebView2 Runtime
- Internet connection
- To run from source: Python 3.10 or newer with Tkinter

---

## Screenshots

*Rendered from Oxygen’s interface with sample content.*

| | |
|---|---|
| **New chat**<br>![New chat](docs/screenshots/start.png) | **Formatted replies and code**<br>![Formatted replies and code](docs/screenshots/chat.png) |
| **Sources**<br>![Sources](docs/screenshots/sources.png) | **Shared files**<br>![Shared files](docs/screenshots/files.png) |
| **Choose files from a folder**<br>![Choose files from a folder](docs/screenshots/folder.png) | **Self Destruct**<br>![Self Destruct](docs/screenshots/self_destruct.png) |

---

## Features

- **Chats:** new, reopen and delete, saved locally.
- **Attachments:** add images and files, with previews.
- **Folder access:** pick a folder, tick the files to share with your next message (text, code, PDF, DOCX).
- **Replies:** live text, then headings, lists, highlights, links and colored code blocks.
- **Sources:** numbered list with thumbnails where Google provides them.
- **Created files:** download PDFs and other files AI Mode produces.
- **Copy:** prompts, answers, code blocks and links.
- **CAPTCHA popup:** appears only when Google asks for a check.
- **Self Destruct:** deletes all Oxygen data and closes the app.

---

## Getting started

### Install

Download `Oxygen-Setup-0.2.0.exe` from [Releases](https://github.com/winserendipity/Oxygen/releases) and run it. The installer is not code-signed, so Windows may show a SmartScreen warning.

### Run from source

```bash
git clone https://github.com/winserendipity/Oxygen.git
cd Oxygen
python -m pip install -r requirements.txt
python -m playwright install chromium
python ai_workspace_ui.py
```

### Build the installer

Install [Inno Setup 6](https://jrsoftware.org/isinfo.php), then double-click `build.bat`. The installer is written to the `installer` folder.

---

## Documentation

Type a message and press **Enter** (**Shift+Enter** adds a line). Use **+** to attach, and **⚙** for folder access or Self Destruct.

| File | Purpose |
|------|---------|
| `ai_workspace_ui.py` | The app and its interface |
| `ai_workspace.py` | Google AI Mode browser bridge |
| `previews.py` | Source lists and thumbnails |
| `access.py` | Folder file sharing |
| `local_models.py` | Local model support (currently switched off) |
| `build.bat`, `installer.iss` | Windows installer build |

---

## Privacy

- Data is saved in the `ai_workspace` folder in your user directory. It is **not encrypted**.
- No Google sign-in is required, but AI Mode is **not anonymous**. Google receives your messages, attachments, IP address, device details and cookies.
- Ticked files are sent to Google with your message.
- AI Mode loads in the background as soon as Oxygen starts.

---

## Known limitations

- Changes to Google's page can cause missing text, stray characters or failures.
- Google may limit use or show CAPTCHAs.
- Local AI models (Ollama and Unsloth) are temporarily switched off.
- A long chat may lose older context if Google's thread cannot be reopened.

---

## Feedback and bug reports

Please [open an issue](https://github.com/winserendipity/Oxygen/issues) with what you did, what you expected, what happened, a screenshot and your Windows version. Remove private information first.

## Project status and roadmap

Oxygen is at **version 0.2.0 (beta)**. Next: more reliable reply formatting and bringing back local models.

---

## Credits and license

Created by **Winserendipity**, with help from Claude (Anthropic). The composer design is inspired by [AI Prompt Input Box](https://21st.dev/@kedhareswer/components/prompt-composer) by Kedhareswer Naidu.

© 2026 Winserendipity. **All rights reserved.** To reuse or collaborate on the source code, please ask the author's permission.
