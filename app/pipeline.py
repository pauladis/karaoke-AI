"""Baixa o clipe, separa a voz e sincroniza a letra."""
import json
import re
import shutil
import subprocess
import sys
import time
import traceback

import torch
import yt_dlp

from . import lyrics


def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf8")
    tmp.replace(path)


def search_videos(query):
    opts = {"quiet": True, "no_warnings": True, "extract_flat": True}
    with yt_dlp.YoutubeDL(opts) as y:
        rows = y.extract_info(f"ytsearch12:{query}", download=False)["entries"]
    return [{"id": r["id"], "title": r.get("title") or "", "channel": r.get("channel") or "",
             "duration": r.get("duration")} for r in rows if r and r.get("duration")]


def download(song, folder, report):
    def hook(d):
        total = d.get("total_bytes") or d.get("total_bytes_estimate")
        if d["status"] == "downloading" and total:
            report("Baixando o clipe", d.get("downloaded_bytes", 0) / total)

    opts = {"quiet": True, "no_warnings": True, "noprogress": True, "noplaylist": True,
            "format": "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b", "merge_output_format": "mp4",
            "outtmpl": str(folder / "clip.%(ext)s"), "progress_hooks": [hook]}
    for attempt in range(3):
        try:
            with yt_dlp.YoutubeDL(opts) as y:
                info = y.extract_info(f"https://www.youtube.com/watch?v={song['id']}")
            break
        except yt_dlp.utils.DownloadError as e:  # o YouTube às vezes recusa um link e aceita o seguinte
            if attempt == 2 or "403" not in str(e):
                raise
            time.sleep(3)
    return info.get("artist") or "", info.get("track") or ""


def separate(folder, work, report):
    wav = work / "audio.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(folder / "clip.mp4"), "-vn", "-ac", "2",
                    "-ar", "44100", str(wav)], check=True, capture_output=True)
    p = subprocess.Popen([sys.executable, "-m", "demucs", "-n", "htdemucs", "--two-stems", "vocals",
                          "-d", "cpu", "-o", str(work), str(wav)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    tail = b""
    while chunk := p.stderr.read1(4096):
        tail = (tail + chunk)[-4000:]
        if m := re.findall(rb"(\d+)%\|", tail):
            report("Separando a voz", int(m[-1]) / 100)
    if p.wait():
        raise RuntimeError("Demucs falhou: " + tail.decode("utf8", "replace")[-300:])
    out = work / "htdemucs" / "audio"
    for name in ("vocals", "no_vocals"):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out / f"{name}.wav"),
                        str(folder / f"{name}.flac")], check=True, capture_output=True)


def load_emissions(folder):
    cache = folder / "emissions.pt"
    if cache.exists():
        return torch.load(cache, weights_only=True).float()
    em = lyrics.emissions(folder / "vocals.flac")
    torch.save(em.half(), cache)
    return em


def process(song, folder, report):
    """Processa a música inteira. Devolve True se achou uma letra que combina com a voz."""
    folder.mkdir(parents=True, exist_ok=True)
    work = folder / "work"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir()
    try:
        report("Baixando o clipe", 0)
        artist, track = download(song, folder, report)
        report("Separando a voz", 0)
        separate(folder, work, report)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    try:
        return find_lyrics(song, folder, report, artist, track)
    except Exception:  # a música já está pronta: toca sem letra, e dá para buscar de novo depois
        traceback.print_exc()
        return False


def find_lyrics(song, folder, report, artist="", track=""):
    report("Procurando a letra", None)
    candidates = lyrics.search(song["title"], song["channel"], artist, track, song.get("query", ""),
                               lyrics.last_voice(folder / "vocals.flac"))
    report("Sincronizando a letra", None)
    lines = lyrics.best(load_emissions(folder), candidates) if candidates else None
    if lines:
        write_json(folder / "lyrics.json", lines)
    return bool(lines)


def set_lyrics(folder, text, report):
    report("Sincronizando a letra", None)
    result = lyrics.align(load_emissions(folder), text)
    if not result:
        raise ValueError("Não consegui encaixar essa letra na música")
    write_json(folder / "lyrics.json", result[0])
