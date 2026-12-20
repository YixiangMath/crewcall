# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = [
#   "mlx-audio==0.6.9",
#   "mlx==0.32.5",
#   "misaki[en]==0.9.4",
#   "torch==2.15.0",
#   "en-core-web-sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl",
# ]
# ///
"""Crewcall's natural voices and ears: Kokoro speaks, Whisper listens, all on this Mac (Apple silicon, through MLX).

Started by a meeting with `uv run --script`, stopped with it. Listens on 127.0.0.1 only and wants the meeting's key on
every request. Versions are pinned: one mlx-audio release produced silence, and torch 2.16 dropped torch.jit.script, which
spaCy's curated-transformers (pulled in by misaki) still uses. Upgrade on purpose and listen.

  voice_server.py --prepare    download the packages and models, say a word, quit
  voice_server.py PORT         serve: GET /health, POST /speak {"text","voice","speed"} -> wav, POST /transcribe (16 kHz mono wav) -> {"text"}"""
import contextlib, hmac, io, json, os, re, sys, threading, warnings, wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

warnings.filterwarnings("ignore")
import mlx.core as mx
import numpy as np

SPEECH = "mlx-community/Kokoro-82M-bf16"
HEARING = "mlx-community/whisper-large-v3-turbo"
HEARING_TOKENIZER = "openai/whisper-large-v3-turbo"
KEY = os.environ.get("CREWCALL_VOICE_KEY", "")
MIN_SECONDS = 0.4    # Whisper invents words from shorter scraps of sound
UNSURE = -1.0        # below this score a transcript is noise, not speech
LARGEST = 32 * 1024 * 1024


class Gpu:
    """one model runs at a time; listening goes before speaking, and speech comes out in the order it was asked for"""

    def __init__(self):
        self.cv = threading.Condition()
        self.busy, self.ears, self.next_ticket, self.serving = False, 0, 0, 0

    @contextlib.contextmanager
    def hold(self, ready):
        with self.cv:
            while self.busy or not ready():
                self.cv.wait()
            self.busy = True
        try:
            yield
        finally:
            with self.cv:
                self.busy = False
                self.cv.notify_all()

    @contextlib.contextmanager
    def listen(self):
        with self.cv:
            self.ears += 1
        try:
            with self.hold(lambda: True):
                yield
        finally:
            with self.cv:
                self.ears -= 1
                self.cv.notify_all()

    @contextlib.contextmanager
    def turn(self):
        with self.cv:
            mine = self.next_ticket
            self.next_ticket += 1
        try:
            yield lambda: self.hold(lambda: not self.ears and self.serving == mine)
        finally:
            with self.cv:
                self.serving += 1
                self.cv.notify_all()


gpu = Gpu()
speech = hearing = None


def load():
    global speech, hearing
    mx.set_cache_limit(512 * 1024 * 1024)
    from mlx_audio.stt.utils import load_model as load_hearing
    from mlx_audio.tts.utils import load_model as load_speech
    speech = load_speech(model_path=SPEECH)
    hearing = load_hearing(HEARING)
    if getattr(hearing, "_processor", "n/a") is None:
        from transformers import WhisperProcessor
        hearing._processor = WhisperProcessor.from_pretrained(HEARING_TOKENIZER)
    # the first run compiles the kernels
    say("Ready.")


def say(text, voice="af_heart", speed=1.0):
    parts = []
    with gpu.turn() as my_turn:
        segments = speech.generate(text=text, voice=voice, speed=speed, lang_code=voice[0])
        while True:
            # held one segment at a time, so a waiting transcription gets in between
            with my_turn():
                r = next(segments, None)
                if r is not None:
                    parts.append(np.array(r.audio, dtype=np.float32).reshape(-1))
            if r is None:
                break
    audio = np.concatenate(parts) if parts else np.zeros(1, dtype=np.float32)
    pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(speech.sample_rate)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


def unloop(text):
    """Whisper sometimes loops: one word many times, or the same sentence twice"""
    words, out = text.split(), []
    for w in words:
        if len(out) >= 3 and all(o.casefold() == w.casefold() for o in out[-3:]):
            continue
        out.append(w)
    sentences = []
    for s in re.split(r"(?<=[.!?])\s+", " ".join(out)):
        if not sentences or s.casefold() != sentences[-1].casefold():
            sentences.append(s)
    return " ".join(sentences).strip()


def hear(body, prompt):
    with wave.open(io.BytesIO(body)) as w:
        if (w.getsampwidth(), w.getnchannels(), w.getframerate()) != (2, 1, 16000):
            raise ValueError("send 16 kHz mono 16 bit wav")
        frames = w.getnframes()
        raw = w.readframes(frames)
    if frames / 16000 < MIN_SECONDS:
        return ""
    audio = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
    kw = {"language": "en", "condition_on_previous_text": False, "compression_ratio_threshold": 2.0, "return_timestamps": False}
    if prompt:
        kw["initial_prompt"] = prompt[-500:]
    with gpu.listen():
        r = hearing.generate(audio, **kw)
    scores = [s["avg_logprob"] for s in (getattr(r, "segments", None) or []) if isinstance(s, dict) and s.get("avg_logprob") is not None]
    if scores and sum(scores) / len(scores) < UNSURE:
        return ""
    return unloop((getattr(r, "text", "") or "").strip())


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        if KEY and hmac.compare_digest(self.headers.get("X-Crewcall-Key", ""), KEY):
            return True
        self.reply(403, {"error": "wrong key"})
        return False

    def do_GET(self):
        if self.allowed():
            self.reply(200, {"ok": True}) if self.path == "/health" else self.reply(404, {})

    def do_POST(self):
        size = int(self.headers.get("Content-Length", 0) or 0)
        if size > LARGEST:
            return self.reply(413, {"error": "too large"})
        body = self.rfile.read(size)
        if not self.allowed():
            return
        url = urlparse(self.path)
        try:
            if url.path == "/speak":
                d = json.loads(body)
                return self.reply(200, say(d["text"], d.get("voice") or "af_heart", float(d.get("speed", 1.0))), "audio/wav")
            if url.path == "/transcribe":
                return self.reply(200, {"text": hear(body, parse_qs(url.query).get("prompt", [""])[0])})
            self.reply(404, {})
        except Exception as e:
            self.reply(500, {"error": f"{type(e).__name__}: {e}"[:300]})


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    load()
    if sys.argv[1] == "--prepare":
        print("voices ready", flush=True)
    else:
        if not KEY:
            sys.exit("CREWCALL_VOICE_KEY is missing")
        ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler).serve_forever()
