"""Explicit Groq transcription and browser speech controls."""
import json
import requests

MAX_AUDIO_BYTES = 20 * 1024 * 1024
READ_ALOUD_THRESHOLD = 90
RELATED_PASSAGE_THRESHOLD = 50


def speech_for_answer(answer, match_score, supported_answer):
    if not supported_answer or match_score is None or match_score < RELATED_PASSAGE_THRESHOLD:
        return None
    if match_score >= READ_ALOUD_THRESHOLD:
        return answer
    return "I found a related passage. Please check it on screen."

def transcribe_audio(content, filename, mime_type, api_key, timeout=60):
    if not api_key: raise ValueError('Groq API key is required')
    if not content or len(content) > MAX_AUDIO_BYTES: raise ValueError('Audio is empty or exceeds 20 MiB')
    response = requests.post('https://api.groq.com/openai/v1/audio/transcriptions',
        headers={'Authorization': f'Bearer {api_key}'},
        files={'file': (filename, content, mime_type)},
        data={'model':'whisper-large-v3-turbo','language':'en','temperature':'0'}, timeout=timeout)
    response.raise_for_status()
    text = response.json()['text']
    if not isinstance(text, str) or not text.strip(): raise ValueError('Transcription was empty')
    return text

def speech_controls(answer):
    # Encode as JavaScript data, including script-closing characters.
    text = json.dumps(answer).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    return """<style>body{color:white;font:15px system-ui}button,select{background:#19314b;color:white;border:1px solid #7698bb;padding:6px;margin:3px}#line{margin:6px}</style>
<button id="play">Play / replay</button><button id="stop">Stop</button>
<label>Speed <select id="speed"><option>0.8</option><option selected>1</option><option>1.25</option><option>1.5</option></select></label>
<div id="line" role="status"></div><script>const text = """ + text + """;
const line=document.querySelector('#line');
let sequence=0;
function stop(){sequence++; speechSynthesis.cancel();line.textContent='';}
document.querySelector('#stop').onclick=stop;
document.querySelector('#play').onclick=()=>{
 if(!window.speechSynthesis){line.textContent='Speech synthesis unavailable.';return;}
 stop();const id=sequence;
 const voice=speechSynthesis.getVoices().find(v=>v.localService && /^en/i.test(v.lang));
 if(!voice){line.textContent='A local English voice is unavailable.';return;}
 const sentences=text.match(/[^.!?]+[.!?]*|[.!?]+/g)||[text];
 function next(i){
  if(id!==sequence || i>=sentences.length)return;
  const speech=new SpeechSynthesisUtterance(sentences[i]);speech.voice=voice;
  speech.rate=Number(document.querySelector('#speed').value);
  speech.onstart=()=>{line.textContent=sentences[i];};
  speech.onend=()=>next(i+1);
  speechSynthesis.speak(speech);
 }
 next(0);
};
if(window.speechSynthesis){speechSynthesis.getVoices();window.addEventListener('pagehide',stop);}
</script>"""
