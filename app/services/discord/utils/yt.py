import asyncio

import yt_dlp
from discord import PCMVolumeTransformer, FFmpegPCMAudio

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
    "source_address": "0.0.0.0",  # bind to ipv4 since ipv6 addresses cause issues sometimes
    # Решение JS-challenge YouTube (PO tokens) для обхода bot-детекта.
    # Солвер берётся из установленного пакета yt-dlp-ejs (без рантайм-качки с GitHub);
    # remote_components — страховка, если встроенного солвера не окажется.
    "js_runtimes": {"deno": {}},
    "remote_components": ["ejs:github"],
}

ffmpeg_options = {"options": "-vn"}


class YTDLSource(PCMVolumeTransformer):
    def __init__(self, source, *, data, volume=0.5):
        super().__init__(source, volume)

        self.data = data

        self.title = data.get("title")
        self.url = data.get("url")

    @classmethod
    async def from_url(cls, url, *, loop=None, stream=False):
        loop = loop or asyncio.get_event_loop()
        with yt_dlp.YoutubeDL(ytdl_format_options) as ydl:
            data = await loop.run_in_executor(
                None, lambda: ydl.extract_info(url, download=not stream)
            )

            if "entries" in data:
                # take first item from a playlist
                data = data["entries"][0]

            filename = data["url"] if stream else ydl.prepare_filename(data)
        return cls(FFmpegPCMAudio(filename, **ffmpeg_options), data=data)