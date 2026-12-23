import json
import re
import streamlit.components.v1 as components

LANG_OPTIONS = {
    "English (India)": {"code": "en-IN", "label": "English"},
    "தமிழ் (Tamil)": {"code": "ta-IN", "label": "Tamil"},
    "हिन्दी (Hindi)": {"code": "hi-IN", "label": "Hindi"},
}


def strip_markdown_for_speech(text: str) -> str:
    """Clean markdown symbols so read-aloud TTS sounds natural."""
    text = re.sub(r"#+\s*", "", text)
    text = re.sub(r"[*_`>]+", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def render_voice_input_widget(lang_code: str = "en-IN"):
    """Render a browser-based Speech-to-Text microphone button (Web Speech API)."""
    safe_lang = json.dumps(lang_code)
    html_code = f"""
    <div style="font-family: sans-serif; padding: 10px 14px; border: 1px solid #c8e6c9; border-radius: 10px; background: #f4f9f4;">
        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
            <button id="stt-start" style="background:#2e7d32; color:white; border:none; padding:8px 14px; border-radius:6px; cursor:pointer; font-weight:600;">
                🎙️ Speak Question
            </button>
            <button id="stt-stop" style="background:#c62828; color:white; border:none; padding:8px 14px; border-radius:6px; cursor:pointer; font-weight:600; display:none;">
                ⏹️ Stop
            </button>
            <span id="stt-status" style="font-size:0.9rem; color:#2e7d32;">Ready (Chrome/Edge recommended)</span>
        </div>
        <textarea id="stt-output" rows="2" placeholder="Your spoken question will appear here. Copy & paste it into the question box below."
            style="width:100%; margin-top:8px; padding:8px; border-radius:6px; border:1px solid #a5d6a7; font-size:0.95rem;"></textarea>
        <button id="stt-copy" style="margin-top:6px; background:#1b5e20; color:white; border:none; padding:5px 10px; border-radius:5px; cursor:pointer; font-size:0.85rem;">
            📋 Copy Transcript
        </button>
    </div>
    <script>
        const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
        const startBtn = document.getElementById("stt-start");
        const stopBtn = document.getElementById("stt-stop");
        const statusEl = document.getElementById("stt-status");
        const outputEl = document.getElementById("stt-output");
        const copyBtn = document.getElementById("stt-copy");

        if (!SpeechRecognition) {{
            statusEl.textContent = "Speech recognition not supported in this browser. Use Chrome or Edge.";
            statusEl.style.color = "#c62828";
            startBtn.disabled = true;
        }} else {{
            const recognition = new SpeechRecognition();
            recognition.lang = {safe_lang};
            recognition.interimResults = true;
            recognition.continuous = true;

            startBtn.onclick = () => {{
                recognition.start();
                startBtn.style.display = "none";
                stopBtn.style.display = "inline-block";
                statusEl.textContent = "Listening (" + {safe_lang} + ")...";
            }};
            stopBtn.onclick = () => {{
                recognition.stop();
                startBtn.style.display = "inline-block";
                stopBtn.style.display = "none";
                statusEl.textContent = "Stopped.";
            }};
            recognition.onresult = (event) => {{
                let transcript = "";
                for (let i = 0; i < event.results.length; i++) {{
                    transcript += event.results[i][0].transcript + " ";
                }}
                outputEl.value = transcript.trim();
            }};
            recognition.onerror = (event) => {{
                statusEl.textContent = "Error: " + event.error;
                statusEl.style.color = "#c62828";
                startBtn.style.display = "inline-block";
                stopBtn.style.display = "none";
            }};
            recognition.onend = () => {{
                startBtn.style.display = "inline-block";
                stopBtn.style.display = "none";
            }};
        }}
        copyBtn.onclick = async () => {{
            if (outputEl.value) {{
                await navigator.clipboard.writeText(outputEl.value);
                statusEl.textContent = "Copied! Paste it into the question box.";
            }}
        }};
    </script>
    """
    components.html(html_code, height=155)


def render_tts_player(text: str, lang_code: str = "en-IN", title: str = "Read Aloud Summary"):
    """Render a browser-based Text-to-Speech player (Web Speech API)."""
    clean_text = strip_markdown_for_speech(text)
    safe_text = json.dumps(clean_text)
    safe_lang = json.dumps(lang_code)
    html_code = f"""
    <div style="font-family: sans-serif; padding: 10px 14px; border: 1px solid #c8e6c9; border-radius: 10px; background: #ffffff; display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
        <span style="font-weight:600; color:#1b5e20;">🔊 {title}</span>
        <button id="tts-play" style="background:#2e7d32; color:white; border:none; padding:6px 12px; border-radius:6px; cursor:pointer; font-weight:600;">
            ▶️ Play
        </button>
        <button id="tts-stop" style="background:#c62828; color:white; border:none; padding:6px 12px; border-radius:6px; cursor:pointer; font-weight:600;">
            ⏹️ Stop
        </button>
        <span id="tts-status" style="font-size:0.85rem; color:#555;">Language: {lang_code}</span>
    </div>
    <script>
        const playBtn = document.getElementById("tts-play");
        const stopBtn = document.getElementById("tts-stop");
        const statusEl = document.getElementById("tts-status");
        const textToSpeak = {safe_text};
        const langCode = {safe_lang};

        playBtn.onclick = () => {{
            if (!('speechSynthesis' in window)) {{
                statusEl.textContent = "Text-to-speech not supported in this browser.";
                return;
            }}
            window.speechSynthesis.cancel();
            const utter = new SpeechSynthesisUtterance(textToSpeak);
            utter.lang = langCode;
            utter.rate = 0.95;
            utter.onstart = () => statusEl.textContent = "Speaking...";
            utter.onend = () => statusEl.textContent = "Finished.";
            utter.onerror = () => statusEl.textContent = "Could not play audio for " + langCode;
            window.speechSynthesis.speak(utter);
        }};
        stopBtn.onclick = () => {{
            if ('speechSynthesis' in window) {{
                window.speechSynthesis.cancel();
                statusEl.textContent = "Stopped.";
            }}
        }};
    </script>
    """
    components.html(html_code, height=62)
