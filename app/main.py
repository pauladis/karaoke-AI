"""Servidor do karaokê na rede local. Rode com: python -m app.main (--local: só neste PC)"""
import io
import ipaddress
import json
import os
import re
import secrets
import shutil
import socket
import sys
import threading
import time
import traceback
import uuid
from contextlib import asynccontextmanager
from http.cookies import SimpleCookie
from pathlib import Path

import segno
import uvicorn
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.responses import PlainTextResponse

from . import pipeline

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("KARAOKE_DATA") or ROOT / "data")
SONGS = DATA / "songs"
QUEUE = DATA / "queue.json"
ACCESS = DATA / "access.json"
STATIC = ROOT / "app" / "static"
MAX_SECONDS = 15 * 60
NAMES = {"localhost.karaoke", "localhost"}
COOKIE = "karaoke"
# O que qualquer celular da rede pode fazer. Todo o resto exige ser este PC ou ter digitado o PIN.
GUEST = {("GET", "/fila"), ("GET", "/api/search"), ("GET", "/api/state"), ("POST", "/api/queue"),
         ("POST", "/api/login")}
SONGS.mkdir(parents=True, exist_ok=True)

wake = threading.Condition(threading.RLock())  # protege songs e queue
songs = {}
pin_lock = threading.Lock()
queue = []  # [{"entry": id único, "song": id da música}]


def load_access():
    if not ACCESS.exists():
        pipeline.write_json(ACCESS, {"pin": f"{secrets.randbelow(10**6):06}", "token": secrets.token_urlsafe(32)})
    return json.loads(ACCESS.read_text(encoding="utf8"))


access = load_access()


def save(song):
    folder = SONGS / song["id"]
    folder.mkdir(exist_ok=True)
    pipeline.write_json(folder / "meta.json", song)


def save_queue():
    pipeline.write_json(QUEUE, queue)


def load():
    for f in SONGS.glob("*/meta.json"):
        song = json.loads(f.read_text(encoding="utf8"))
        if song["status"] == "processing":  # o app fechou no meio
            song["status"] = "waiting"
        songs[song["id"]] = song
    if QUEUE.exists():
        queue.extend(e for e in json.loads(QUEUE.read_text(encoding="utf8")) if e["song"] in songs)


def remove_folder(folder):
    """Apaga a pasta. O Windows segura arquivos abertos, então insiste um pouco."""
    for _ in range(10):
        shutil.rmtree(folder, ignore_errors=True)
        if not folder.exists():
            return True
        time.sleep(0.2)
    return False


def next_job():
    order = [e["song"] for e in queue] + list(songs)
    return next((songs[i] for i in order if i in songs and songs[i]["status"] == "waiting"), None)


def worker():
    while True:
        with wake:
            while not (song := next_job()):
                wake.wait()
            text = song.pop("new_lyrics", None)
            song.update(status="processing", step="Preparando", progress=None, error=None)

        def report(step, progress):
            song.update(step=step, progress=progress)

        folder, changes = SONGS / song["id"], {}
        try:
            if text == "":  # pedido para procurar de novo
                if not pipeline.find_lyrics(song, folder, report):
                    raise ValueError("Não achei uma letra que combine com a voz")
                changes["has_lyrics"] = True
            elif text is not None:
                pipeline.set_lyrics(folder, text, report)
                changes["has_lyrics"] = True
            else:
                changes["has_lyrics"] = pipeline.process(song, folder, report)
            changes["status"] = "ready"
        except Exception as e:
            traceback.print_exc()
            message = re.sub(r"\x1b\[[0-9;]*m", "", str(e))[:300] or type(e).__name__
            # Se só a letra falhou, a música continua tocável.
            changes = {"status": "ready" if text is not None else "error", "error": message}
        with wake:
            song.update(changes, step=None, progress=None)
            if song.pop("discard", False):  # a biblioteca foi limpa durante o processamento
                del songs[song["id"]]
                remove_folder(folder)
            else:
                save(song)


@asynccontextmanager
async def lifespan(_):
    load()
    threading.Thread(target=worker, daemon=True).start()
    yield


def private_ip(text):
    try:
        return ipaddress.ip_address(text).is_private
    except ValueError:
        return False


def is_this_pc(address):
    return ipaddress.ip_address(address).is_loopback


def lan_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("8.8.8.8", 80))  # não envia nada: só descobre qual placa de rede seria usada
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


class Gate:
    """Recusa quem vem de fora da rede ou usa outro nome de site, e limita os convidados."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            headers = dict(scope["headers"])
            host = headers.get(b"host", b"").decode("latin1").rsplit(":", 1)[0].lower()
            if not private_ip(scope["client"][0]) or not (host in NAMES or private_ip(host)):
                return await PlainTextResponse("Acesso só pela rede local", 403)(scope, receive, send)
            morsel = SimpleCookie(headers.get(b"cookie", b"").decode("latin1")).get(COOKIE)
            trusted = is_this_pc(scope["client"][0]) or (
                morsel and secrets.compare_digest(morsel.value.encode(), access["token"].encode()))
            if not trusted and (scope["method"], scope["path"]) not in GUEST:
                if scope["path"] == "/":
                    page = FileResponse(STATIC / "entrar.html", headers={"Cache-Control": "no-store"})
                    return await page(scope, receive, send)
                return await PlainTextResponse("Só a tela principal pode fazer isso", 403)(scope, receive, send)
        await self.app(scope, receive, send)


app = FastAPI(lifespan=lifespan)
app.add_middleware(Gate)


class Add(BaseModel):
    id: str = Field(pattern=r"^[\w-]{11}$")
    title: str = Field(default="", max_length=300)
    channel: str = Field(default="", max_length=200)
    duration: float = 0
    query: str = Field(default="", max_length=200)  # o que a pessoa buscou; ajuda a achar a letra


class Pin(BaseModel):
    pin: str = Field(max_length=20)


class Lyrics(BaseModel):
    text: str = Field(min_length=1, max_length=20000)


class Offset(BaseModel):
    offset: float = Field(ge=-30, le=30)


def get_song(song_id):
    if song_id not in songs:
        raise HTTPException(404, "Música não encontrada")
    return songs[song_id]


@app.get("/api/search")
def search(q: str):
    if not q.strip():
        return []
    try:
        return pipeline.search_videos(q.strip()[:200])
    except Exception:
        traceback.print_exc()
        raise HTTPException(502, "A busca no YouTube falhou. Tente de novo ou atualize o yt-dlp.")


@app.get("/api/state")
def state():
    with wake:
        hidden = ("new_lyrics",)
        return {"queue": list(queue),
                "songs": {i: {k: v for k, v in s.items() if k not in hidden}
                          for i, s in songs.items() if not s.get("discard")}}


@app.post("/api/queue")
def add(item: Add):
    with wake:
        song = songs.get(item.id)
        if not song:
            if item.duration > MAX_SECONDS:
                raise HTTPException(400, "Vídeo longo demais (máximo de 15 minutos)")
            song = songs[item.id] = {**item.model_dump(), "status": "waiting", "step": None, "progress": None,
                                     "error": None, "offset": 0, "has_lyrics": False}
        elif song.pop("discard", False):  # pediu de novo antes de ela ser descartada
            pass
        elif song["status"] == "error":
            song.update(status="waiting", error=None)
        save(song)
        queue.append({"entry": uuid.uuid4().hex, "song": item.id})
        save_queue()
        wake.notify()


@app.delete("/api/queue/{entry}")
def remove(entry: str):
    with wake:
        gone = [e["song"] for e in queue if e["entry"] == entry]
        queue[:] = [e for e in queue if e["entry"] != entry]
        save_queue()
        for i in gone:  # quem ainda nem começou a baixar sai de vez
            if songs[i]["status"] == "waiting" and not (SONGS / i / "vocals.flac").exists() \
                    and all(e["song"] != i for e in queue):
                del songs[i]
                shutil.rmtree(SONGS / i, ignore_errors=True)


@app.post("/api/queue/{entry}/top")
def to_top(entry: str):
    with wake:
        queue.sort(key=lambda e: e["entry"] != entry)
        save_queue()


@app.post("/api/songs/{song_id}/lyrics")
def lyrics(song_id: str, body: Lyrics):
    request_lyrics(song_id, body.text)


@app.post("/api/songs/{song_id}/lyrics/search")
def search_lyrics(song_id: str):
    request_lyrics(song_id, "")


def request_lyrics(song_id, text):
    with wake:
        song = get_song(song_id)
        if song["status"] != "ready":
            raise HTTPException(409, "Espere a música terminar de processar")
        song.update(status="waiting", new_lyrics=text, error=None)
        wake.notify()


@app.post("/api/songs/{song_id}/offset")
def offset(song_id: str, body: Offset):
    with wake:
        song = get_song(song_id)
        song["offset"] = body.offset
        save(song)


@app.delete("/api/songs/{song_id}")
def delete(song_id: str):
    with wake:
        if get_song(song_id)["status"] == "processing":
            raise HTTPException(409, "A música está sendo processada")
        del songs[song_id]
        queue[:] = [e for e in queue if e["song"] != song_id]
        save_queue()
        shutil.rmtree(SONGS / song_id, ignore_errors=True)


@app.delete("/api/songs")
def clear():
    """Apaga todas as músicas, letras e a fila."""
    with wake:
        queue.clear()
        save_queue()
        busy = {i for i, s in songs.items() if s["status"] == "processing"}
        for i in busy:  # em uso agora: o processamento apaga quando terminar
            songs[i]["discard"] = True
            (SONGS / i / "meta.json").unlink(missing_ok=True)  # não volta se o app fechar antes
        folders = [f for f in SONGS.iterdir() if f.is_dir() and f.name not in busy]
        size = sum(f.stat().st_size for d in folders for f in d.rglob("*") if f.is_file())
        for i in [i for i in songs if i not in busy]:
            del songs[i]
        stuck = [f.name for f in folders if not remove_folder(f)]
    if stuck:
        raise HTTPException(409, f"{len(stuck)} música(s) em uso não foram apagadas por completo. "
                                 "Feche o player em outras abas e limpe de novo")
    return {"freed_mb": round(size / 1e6), "processing": len(busy)}


@app.post("/api/login")
def login(body: Pin, response: Response):
    with pin_lock:  # uma tentativa por vez, e errar custa um segundo
        if not secrets.compare_digest(body.pin.strip().encode(), access["pin"].encode()):
            time.sleep(1)
            raise HTTPException(403, "PIN errado")
    response.set_cookie(COOKIE, access["token"], max_age=365 * 86400, httponly=True, samesite="strict")


def guest_url(request):
    port = request.url.port
    return f"http://{lan_ip()}{f':{port}' if port and port != 80 else ''}/fila"


@app.get("/api/info")
def info(request: Request):
    """Endereço para os celulares; o PIN só aparece neste PC."""
    return {"url": guest_url(request), "pin": access["pin"] if is_this_pc(request.client.host) else None}


@app.get("/api/qr.svg")
def qr(request: Request):
    out = io.BytesIO()
    segno.make(guest_url(request), micro=False).save(out, kind="svg", scale=4, border=3, light="#fff")
    return Response(out.getvalue(), media_type="image/svg+xml", headers={"Cache-Control": "no-store"})


@app.get("/fila")
def guest_page():
    return FileResponse(STATIC / "fila.html", headers={"Cache-Control": "no-cache"})


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-cache"})


app.mount("/media", StaticFiles(directory=SONGS))

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1" if "--local" in sys.argv else "0.0.0.0", port=80, access_log=False)
