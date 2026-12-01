"""Giọng đọc. Chọn engine trong script.json -> "voice": {"engine": "edge" | "vieneu", ...}.

- edge   : giọng Microsoft (vi-VN-NamMinhNeural / vi-VN-HoaiMyNeural), cần mạng. Dùng tạm.
- vieneu : VieNeu-TTS chạy trên máy (CPU). Cần đăng nhập HuggingFace và đồng ý điều khoản neucodec.
- clonevoice : giọng clone trong app CloneVoice (D:/clonevoice), chạy trên máy bằng GPU Vulkan.
               {"engine":"clonevoice","voice":"Quốc Bảo","speed":1.2,"steps":16}
               Model OmniVoice là CC-BY-NC: chỉ dùng phi thương mại.
Mỗi câu được lưu cache theo nội dung, sửa câu nào chỉ đọc lại câu đó.
"""
import asyncio
import hashlib
import json
import subprocess
from pathlib import Path

import soundfile as sf

_vieneu = None


def _key(text, voice):
    raw = json.dumps([text, voice], ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]


def _to_wav(src, dst):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-ac", "1", "-ar", "44100",
                    "-af", "silenceremove=start_periods=1:start_threshold=-45dB:stop_periods=-1:stop_threshold=-45dB:stop_duration=0.25",
                    str(dst)], check=True)


def _edge(text, voice, out_mp3):
    import edge_tts

    async def run():
        c = edge_tts.Communicate(text, voice.get("name", "vi-VN-NamMinhNeural"),
                                 rate=voice.get("rate", "+10%"), pitch=voice.get("pitch", "+0Hz"))
        await c.save(str(out_mp3))

    import time
    for attempt in range(5):
        try:
            asyncio.run(run())
            return
        except Exception as e:  # dịch vụ hay ngắt kết nối tạm thời
            if attempt == 4:
                raise
            print(f"  giọng edge lỗi ({type(e).__name__}), thử lại sau {3 * (attempt + 1)}s")
            time.sleep(3 * (attempt + 1))


def _vieneu_say(text, voice, out_wav):
    global _vieneu
    if _vieneu is None:
        from vieneu import VieNeuTTS
        _vieneu = VieNeuTTS()
    kw = {}
    if voice.get("preset"):
        kw["voice"] = _vieneu.get_preset_voice(voice["preset"])
    audio = _vieneu.infer(text, **kw)
    _vieneu.save(audio, str(out_wav))


class _CloneVoice:
    """Gọi thẳng engine audio.cpp (OmniVoice) của app CloneVoice, không cần mở app.

    Lưu ý giấy phép: model OmniVoice là CC-BY-NC (phi thương mại).
    """

    RESTART_EVERY = 8  # audio.cpp Vulkan trên RX 580 hay tự thoát sau ~15 lượt trong một tiến trình

    def __init__(self, voice, work_dir: Path):
        import atexit
        self.app = Path(voice.get("app_dir", "D:/clonevoice/dist/CloneVoice"))
        self.backend = voice.get("backend", "vulkan")
        self.work = work_dir / "clonevoice-engine"
        self.work.mkdir(parents=True, exist_ok=True)
        self.proc, self.port, self.count = None, None, 0
        self.model_id = "omnivoice-aff"
        self.voice_wav, self.voice_text = self._find_voice(voice.get("voice", "Quốc Bảo"))
        atexit.register(self.stop)

    def _find_voice(self, name):
        for vj in (self.app / "data" / "voices").glob("*/voice.json"):
            meta = json.loads(vj.read_text(encoding="utf-8"))
            if meta.get("name", "").lower() == name.lower() or vj.parent.name.startswith(name):
                return vj.parent / "reference.wav", meta["transcript"]
        raise ValueError(f"Không thấy giọng '{name}' trong {self.app / 'data' / 'voices'}")

    def start(self):
        import socket
        import time
        import urllib.request
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        self.port = s.getsockname()[1]
        s.close()
        cfg = self.work / "server.json"
        cfg.write_text(json.dumps({
            "host": "127.0.0.1", "port": self.port, "backend": self.backend, "device": 0, "threads": 12,
            "lazy_load": False, "ui_enabled": False, "ui_management": False, "max_loaded_models": 1,
            "idle_unload_ms": 0, "max_request_body_bytes": 1048576, "busy_timeout_ms": 0,
            "models": [{"id": self.model_id, "family": "omnivoice", "task": "tts", "mode": "offline",
                        "path": str((self.app / "models" / "OmniVoice-GGUF" / "omnivoice-q8.gguf").resolve())}],
        }), encoding="utf-8")
        tmp = self.work / "tmp"
        tmp.mkdir(exist_ok=True)
        import os
        env = dict(os.environ, TEMP=str(tmp), TMP=str(tmp), TMPDIR=str(tmp))
        exe = self.app / "engines" / self.backend / "audiocpp_server.exe"
        self.log = open(self.work / "engine.log", "ab")
        self.proc = subprocess.Popen([str(exe), "--config", str(cfg), "--no-ui"], cwd=str(exe.parent), env=env,
                                     stdout=self.log, stderr=self.log, creationflags=0x08000000)
        deadline = time.time() + 300
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(f"Engine CloneVoice thoát sớm, xem {self.work / 'engine.log'}")
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/v1/models", timeout=2) as r:
                    if self.model_id in r.read().decode("utf-8", "ignore"):
                        self.count = 0
                        return
            except OSError:
                pass
            time.sleep(1)
        raise RuntimeError("Engine CloneVoice không sẵn sàng sau 5 phút")

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait(timeout=10)
        self.proc = None

    def say(self, text, voice, out_wav):
        import urllib.request
        for attempt in range(3):
            if self.proc is None or self.proc.poll() is not None or self.count >= self.RESTART_EVERY:
                self.stop()
                self.start()
            body = json.dumps({
                "model": self.model_id, "input": text, "voice_ref": str(self.voice_wav.resolve()),
                "reference_text": self.voice_text, "response_format": "wav", "speed": voice.get("speed", 1.0),
                "options": {"language": "vi", "num_inference_steps": voice.get("steps", 16),
                            "text_chunk_size": voice.get("chunk", 200)},
            }).encode("utf-8")
            req = urllib.request.Request(f"http://127.0.0.1:{self.port}/v1/audio/speech", data=body,
                                         headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=900) as r:
                    Path(out_wav).write_bytes(r.read())
                self.count += 1
                return
            except OSError as e:
                print(f"  CloneVoice lỗi ({e}), khởi động lại engine")
                self.stop()
        raise RuntimeError("CloneVoice không tạo được giọng sau 3 lần")


_clone = None


def say(text, voice, cache_dir: Path) -> Path:
    """Trả về file wav 44.1 kHz mono đã cắt khoảng lặng đầu/cuối."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    k = _key(text, voice)
    final = cache_dir / f"{k}.wav"
    if final.exists():
        return final
    engine = voice.get("engine", "edge")
    if engine == "edge":
        raw = cache_dir / f"{k}.mp3"
        _edge(text, voice, raw)
    elif engine == "vieneu":
        raw = cache_dir / f"{k}_raw.wav"
        _vieneu_say(text, voice, raw)
    elif engine == "clonevoice":
        global _clone
        if _clone is None:
            _clone = _CloneVoice(voice, cache_dir.parent)
        raw = cache_dir / f"{k}_raw.wav"
        _clone.say(text, voice, raw)
    else:
        raise ValueError(f"Engine giọng không hỗ trợ: {engine}")
    _to_wav(raw, final)
    raw.unlink(missing_ok=True)
    return final


def duration(path: Path) -> float:
    info = sf.info(str(path))
    return info.frames / info.samplerate
