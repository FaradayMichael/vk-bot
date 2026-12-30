import asyncio
import logging
import subprocess
import threading

import requests
import yt_dlp
from discord import PCMVolumeTransformer, AudioSource

logger = logging.getLogger(__name__)

ytdl_format_options = {
    "format": "bestaudio/best",
    "outtmpl": "%(extractor)s-%(id)s-%(title)s.%(ext)s",
    "restrictfilenames": True,
    "noplaylist": True,
    "nocheckcertificate": True,
    "ignoreerrors": False,
    "logtostderr": False,
    "quiet": True,
    "no_warnings": True,
    "default_search": "auto",
    "source_address": "0.0.0.0",  # bind to ipv4 (ipv6 causes issues)
    # Решение JS-challenge YouTube (PO tokens) для обхода bot-детекта.
    # Солвер берётся из установленного пакета yt-dlp-ejs (без рантайм-качки с GitHub);
    # remote_components — страховка, если встроенного солвера не окажется.
    "js_runtimes": {"deno": {}},
    "remote_components": ["ejs:github"],
}

# 20ms кадр 48kHz stereo 16-bit PCM — формат, который discord.py ожидает
# от не-Opus AudioSource (3840 байт на кадр).
_PCM_FRAME_BYTES = 3840


class PipePCMSource(AudioSource):
    """Стримит аудио через pipe, а не даёт ffmpeg скачивать URL самому.

    Python (requests) тянет байты по URL и пишет их в stdin ffmpeg,
    а ffmpeg только декодирует входящий поток в PCM (s16le, 48kHz, stereo).

    Это обходит TLS-блок googlevideo в отношении именно ffmpeg: ffmpeg не
    выполняет сетевых запросов сам, поэтому его TLS-стек роли не играет —
    сетью занят requests, который googlevideo пускает.
    """

    def __init__(self, url: str):
        self._proc = subprocess.Popen(
            [
                "ffmpeg",
                "-loglevel", "error",
                "-i", "pipe:0",
                "-f", "s16le", "-ar", "48000", "-ac", "2",
                "pipe:1",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )
        self._closed = False
        self._feeder = threading.Thread(target=self._feed, args=(url,), daemon=True)
        self._feeder.start()

    def _feed(self, url: str) -> None:
        try:
            with requests.get(
                url, stream=True, headers={"User-Agent": "Mozilla/5.0"}, timeout=30
            ) as resp:
                resp.raise_for_status()
                for chunk in resp.iter_content(chunk_size=16384):
                    if self._closed or self._proc.poll() is not None:
                        break
                    if chunk:
                        self._proc.stdin.write(chunk)
                        self._proc.stdin.flush()
        except Exception as e:
            logger.error(f"PipePCMSource: failed to feed audio stream: {e}")
        finally:
            try:
                self._proc.stdin.close()
            except Exception:
                pass

    def read(self) -> bytes:
        if self._closed:
            return b""
        try:
            return self._proc.stdout.read(_PCM_FRAME_BYTES)
        except Exception:
            return b""

    def is_opus(self) -> bool:
        return False

    def seek(self) -> None:
        # live-поток, перемотка невозможна
        pass

    def cleanup(self) -> None:
        self._closed = True
        try:
            self._proc.stdin.close()
        except Exception:
            pass
        try:
            self._proc.terminate()
            self._proc.wait(timeout=5)
        except Exception:
            try:
                self._proc.kill()
            except Exception:
                pass


class YTDLSource(PCMVolumeTransformer):
    def __init__(self, source, *, data, volume=0.5):
        super().__init__(source, volume)

        self.data = data

        self.title = data.get("title")
        self.url = data.get("url")

    @classmethod
    async def from_url(cls, url, *, loop=None):
        loop = loop or asyncio.get_event_loop()
        with yt_dlp.YoutubeDL(ytdl_format_options) as ydl:
            # download=False: нам нужен только URL потока, само аудио стримится
            # в PipePCMSource по мере воспроизведения (без предзагрузки файла).
            data = await loop.run_in_executor(
                None, lambda: ydl.extract_info(url, download=False)
            )

            if "entries" in data:
                # take first item from a playlist
                data = data["entries"][0]

            audio_url = cls._resolve_audio_url(data)

        return cls(PipePCMSource(audio_url), data=data)

    @staticmethod
    def _resolve_audio_url(data) -> str:
        audio_url = data.get("url")
        if audio_url:
            return audio_url

        # фолбэк: взять лучший отдельный аудио-формат
        formats = [
            f
            for f in data.get("formats", [])
            if f.get("acodec") not in (None, "none")
            and f.get("vcodec") in (None, "none")
            and f.get("url")
        ]
        formats.sort(key=lambda f: (f.get("abr") or f.get("tbr") or 0), reverse=True)
        if not formats:
            raise ValueError("No available audio format for the video")
        return formats[0]["url"]
