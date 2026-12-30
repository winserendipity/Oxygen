[README.md](https://github.com/user-attachments/files/36993280/README.md)
# Oxygen

**A desktop AI chat workspace for Google AI Mode and local AI models.**
Keep every conversation and image on your own computer, with no API key needed for AI Mode.

![Status](https://img.shields.io/badge/status-beta-orange)
![Version](https://img.shields.io/badge/version-0.1.0-blue)
![Platform](https://img.shields.io/badge/platform-Windows-0078D4)
![Language](https://img.shields.io/badge/language-Python-3776AB)
![UI](https://img.shields.io/badge/UI-pywebview-41CD52)

> **Oxygen is an early personal project.** It is not affiliated with Google, Ollama or Unsloth. AI Mode support works by automating a browser and reading Google's page, so it can break at any time. [Google's terms](https://policies.google.com/terms) restrict automated access; use it at your own risk.

---

## Table of contents

1. [About](#about)
2. [Purpose](#purpose)
3. [Platform and compatibility](#platform-and-compatibility)
4. [Built with](#built-with)
5. [System requirements](#system-requirements)
6. [Features](#features)
7. [Getting started](#getting-started)
8. [Documentation](#documentation)
9. [Privacy](#privacy)
10. [Known limitations](#known-limitations)
11. [Feedback and bug reports](#feedback-and-bug-reports)
12. [Project status and roadmap](#project-status-and-roadmap)
13. [Credits and license](#credits-and-license)

---

## About

**Oxygen** is a desktop chat app with two kinds of AI behind one window: [Google AI Mode](https://www.google.com/?udm=50) and models running locally through Ollama or Unsloth.

## Purpose

- **Organize** separate chats that stay saved on your machine.
- **Attach** images and keep them with their chat.
- **Choose** between web-connected answers and local models.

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
- **Local models:** Ollama and Unsloth HTTP APIs

## System requirements

- Python 3.10 or newer (with Tkinter, included in the python.org installer)
- Microsoft Edge WebView2 runtime (Windows)
- Internet connection for AI Mode
- For local models: Ollama or Unsloth, and enough memory for the model you pick

## Features

- **Chats:** new, reopen and delete, saved locally.
- **Images:** attach to a prompt (local models need vision support).
- **Formatted replies:** headings, lists, highlights, links and colored code blocks.
- **Copy:** copy an answer or a code block; right-click a link to copy or open it.
- **Quick prompts:** Research, Compare and Explain.
- **Local models:** model selector, Stop button, context length, model location and Unsloth API key.
- **CAPTCHA popup:** a small browser window appears only when Google asks for a check.

## Getting started

```bash
git clone https://github.com/winserendipity/Oxygen.git
cd Oxygen
python -m pip install -r requirements.txt
python -m playwright install chromium
python ai_workspace_ui.py
```

## Documentation

### Using Google AI Mode

Type a message and press **Enter** (**Shift+Enter** adds a line). Daily limits may apply.

### Using local models

1. **Ollama:** download a model. It appears in the model selector beside the send button.
2. **Unsloth:** open Unsloth, create an API key, then paste it into Oxygen under the **⚙** button.
3. For Ollama, **Context length** sets the model's context. For Unsloth it only limits the history sent.
4. **Model location** applies only when Oxygen starts Ollama itself.

### Project files

| File | Purpose |
|------|---------|
| `ai_workspace_ui.py` | The app and its interface |
| `ai_workspace.py` | Google AI Mode browser bridge |
| `local_models.py` | Ollama and Unsloth connection |

## Privacy

- Chats, images and settings are saved in the `ai_workspace` folder in your user directory. They are **not encrypted**, and the Unsloth API key is stored as plain text.
- No Google sign-in is required, but AI Mode is **not anonymous**. Google receives your messages, images, IP address, device details and cookies.
- Local models run on your computer. A cloud provider connected inside Unsloth is not local.

## Known limitations

- Changes to Google's page can cause missing text, stray characters or failures.
- AI Mode replies appear after they finish, without live streaming.
- Stop is available for local models only.
- A long chat may lose older context if Google's thread cannot be reopened.

## Feedback and bug reports

Please [open an issue](https://github.com/winserendipity/Oxygen/issues) with what you did, what you expected, what happened, a screenshot and your Windows version. Remove private information first.

## Project status and roadmap

Oxygen is at **version 0.1.0 (beta)**. Current focus: fixing bugs and making reply formatting more reliable.

## Credits and license

Created by **Winserendipity**, with help from Claude (Anthropic). The composer design is inspired by [AI Prompt Input Box](https://21st.dev/@kedhareswer/components/prompt-composer) by Kedhareswer Naidu.

© 2026 Winserendipity. **All rights reserved.** To reuse or collaborate on the source code, please ask the author's permission.
