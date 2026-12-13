"""Explicit Groq transcription and browser speech controls."""
import json
import requests

MAX_AUDIO_BYTES = 20 * 1024 * 1024

def transcribe_audio(content, filename, mime_type, api_key, timeout=60):
    if not api_key: raise ValueError('Groq API key is required')
    if not content or len(content) > MAX_AUDIO_BYTES: raise ValueError('Audio is empty or exceeds 20 MiB')
    response = requests.post('https://api.groq.com/openai/v1/audio/transcriptions',
        headers={'Authorization': f'Bearer {api_key}'},
        files={'file': (filename, content, mime_type)},
        data={'model':'whisper-large-v3-turbo'}, timeout=timeout)
    response.raise_for_status()
    text = response.json()['text']
    if not isinstance(text, str) or not text.strip(): raise ValueError('Transcription was empty')
    return text

def speech_controls(answer):
    # Encode as JavaScript data, including script-closing characters.
    text = json.dumps(answer).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    return '''<style>button{background:#17334a;color:#eef7ff;border:1px solid #3f7fa4;padding:8px;margin:4px;border-radius:5px}</style><button id="play">Play answer</button><button id="stop">Stop</button><span id="status"></span><script>const text = ''' + text + '''; const status=document.getElementById('status'); if (!('speechSynthesis' in window)) { status.textContent='Speech synthesis unavailable; read the text answer.'; } else { document.getElementById('play').onclick=()=>{speechSynthesis.cancel(); speechSynthesis.speak(new SpeechSynthesisUtterance(text));}; document.getElementById('stop').onclick=()=>speechSynthesis.cancel(); }</script>'''
