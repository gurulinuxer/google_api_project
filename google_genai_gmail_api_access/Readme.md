# README

This guide explains how to run a simple Google Gemini (GenAI) example in Python that sends a text prompt and prints the AI response.[web:21]

---

## 1. Prerequisites

1. You must have:
   - A Google account.
   - Python 3.9+ installed on your system.[web:21]
2. You should be able to run commands in:
   - Terminal (Linux / macOS), or
   - PowerShell / Command Prompt (Windows).

---

## 2. Get a Gemini API key

1. Open your browser and go to: https://ai.google.dev.[web:21]
2. Sign in with your Google account.
3. Go to **Get API key** (or **API keys** section in Google AI Studio).[web:21]
4. Create a new API key.
5. Copy the key value and keep it safe (you will use it in the next section).

---

## 3. Set the `GEMINI_API_KEY` environment variable

### 3.1 On Linux / macOS (bash / zsh)

1. Open a terminal.
2. Run:

   ```bash
   export GEMINI_API_KEY="YOUR_API_KEY_HERE"

## Install required Python packages
pip install google-genai
## This installs the official Google Gen AI SDK.

<!-- Next steps
Once this script works:

Replace the static prompt with your own text.

Pass in content from other sources (e.g., your Google Sheet data).

Wrap this logic into functions that you can call from your main application. -->