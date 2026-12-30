import json
import re
import shutil
import subprocess
import threading

import pytest
from conftest import browser

from app import main, pipeline

A, B, C = "AAAAAAAAAAA", "BBBBBBBBBBB", "CCCCCCCCCCC"


def add(client, song=A, **extra):
    return client.post("/api/queue", json={"id": song, "title": f"Música {song[0]}", "duration": 200, **extra})


def state(client):
    r = client.get("/api/state")
    assert r.status_code == 200
    return r.json()


@pytest.fixture
def fake(monkeypatch):
    """Troca o processamento pesado por um de mentira; fake["process"] pode ser trocado no teste."""
    steps = {"process": lambda song, folder, report: (folder / "vocals.flac").write_bytes(b"x" * 10) and True,
             "find": lambda song, folder, report: True, "set": lambda folder, text, report: None}
    monkeypatch.setattr(pipeline, "process", lambda *a: steps["process"](*a))
    monkeypatch.setattr(pipeline, "find_lyrics", lambda *a: steps["find"](*a))
    monkeypatch.setattr(pipeline, "set_lyrics", lambda *a: steps["set"](*a))
    return steps


def fail(message):
    def run(*args):
        raise RuntimeError(message)
    return run


# ---------- Acesso ----------

def test_paginas_abrem(client):
    for page in ("/", "/fila", "/api/qr.svg"):
        assert client.get(page).status_code == 200


@pytest.mark.parametrize("ip, host, code", [
    ("192.168.0.20", "karaoke.local", 200), ("192.168.0.20", "192.168.0.10", 200),
    ("127.0.0.1", "LOCALHOST", 200), ("127.0.0.1", "localhost:8080", 200),
    ("8.8.8.8", "karaoke.local", 403), ("127.0.0.1", "site-malvado.com", 403),
    ("127.0.0.1", "8.8.8.8", 403), ("127.0.0.1", "localhost.malvado.com", 403),
])
def test_so_a_rede_local_entra(ip, host, code):
    assert browser(ip).get("/api/state", headers={"host": host}).status_code == code


def test_arquivos_de_fora_da_biblioteca_nao_saem(client):
    main.save_queue()
    for path in ("/media/../queue.json", "/media/%2e%2e/queue.json", "/media/..%5cqueue.json"):
        assert client.get(path).status_code == 404


# ---------- Fila ----------

def test_adicionar_com_e_sem_nome(client):
    add(client, A, by="  Tia   Márcia ")
    add(client, B)
    assert [(e["song"], e["by"]) for e in state(client)["queue"]] == [(A, "Tia Márcia"), (B, "")]


def test_mesma_musica_duas_vezes_processa_uma(client):
    add(client, by="Ana")
    add(client, by="João")
    s = state(client)
    assert len(s["queue"]) == 2 and len(s["songs"]) == 1


@pytest.mark.parametrize("bad", [
    {"id": "curto"}, {"id": A + "A"}, {"id": "../../../../x"}, {"id": "ááááááááááá"}, {"id": A + "\n"},
    {"id": None}, {"by": "x" * 41}, {"title": "x" * 301}, {"duration": "abc"}, {"duration": -5},
])
def test_pedidos_invalidos_sao_recusados(client, bad):
    assert client.post("/api/queue", json={"id": A, **bad}).status_code == 422
    assert state(client) == {"queue": [], "songs": {}}


@pytest.mark.parametrize("number", ["NaN", "Infinity", "-Infinity"])
def test_numero_invalido_nao_derruba_a_tela_de_todo_mundo(client, number):
    client.post("/api/queue", content=f'{{"id": "{A}", "duration": {number}}}', headers={"content-type": "application/json"})
    assert state(client)["songs"] == {}


def test_video_longo_demais(client):
    assert add(client, duration=901).status_code == 400
    assert add(client, duration=900).status_code == 200


def test_tirar_da_fila(client):
    add(client, A)
    add(client, A)
    add(client, B)
    first, second, _ = state(client)["queue"]
    client.delete(f"/api/queue/{first['entry']}")
    assert A in state(client)["songs"]  # ainda está na fila uma vez
    client.delete(f"/api/queue/{second['entry']}")
    assert list(state(client)["songs"]) == [B]  # nem começou a baixar: some
    assert client.delete("/api/queue/nao-existe").status_code == 200


def test_tirar_da_fila_nao_apaga_musica_pronta(client, fake):
    add(client)
    main.work_once()
    client.delete(f"/api/queue/{state(client)['queue'][0]['entry']}")
    assert state(client)["songs"][A]["status"] == "ready"


def test_passar_a_frente_mantem_a_ordem_do_resto(client):
    for s in (A, B, C):
        add(client, s)
    client.post(f"/api/queue/{state(client)['queue'][2]['entry']}/top")
    assert [e["song"] for e in state(client)["queue"]] == [C, A, B]
    client.post("/api/queue/nao-existe/top")
    assert [e["song"] for e in state(client)["queue"]] == [C, A, B]


def test_varios_celulares_ao_mesmo_tempo():
    def guest(n):
        for _ in range(5):
            add(browser(f"192.168.0.{n}"), A if n % 2 else B, by=f"P{n}")
    threads = [threading.Thread(target=guest, args=(n,)) for n in range(1, 9)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    s = state(browser())
    assert len(s["queue"]) == 40 and len({e["entry"] for e in s["queue"]}) == 40
    assert json.loads(main.QUEUE.read_text(encoding="utf8")) == s["queue"]


# ---------- Processamento ----------

def test_processa_na_ordem_da_fila(client, fake):
    order = []
    fake["process"] = lambda song, folder, report: order.append(song["id"]) or True
    for s in (A, B, C):
        add(client, s)
    client.post(f"/api/queue/{state(client)['queue'][2]['entry']}/top")
    for _ in range(3):
        main.work_once()
    assert order == [C, A, B]


def test_download_com_erro_nao_para_a_fila(client, fake):
    fake["process"] = fail("\x1b[0;31mERROR:\x1b[0m vídeo indisponível " + "x" * 500)
    add(client, A)
    add(client, B)
    main.work_once()
    song = state(client)["songs"][A]
    assert song["status"] == "error" and song["error"].startswith("ERROR: vídeo") and len(song["error"]) <= 300
    fake["process"] = lambda *a: True
    main.work_once()
    assert state(client)["songs"][B]["status"] == "ready"
    add(client, A)  # pedir de novo tenta outra vez
    main.work_once()
    assert state(client)["songs"][A]["status"] == "ready" and state(client)["songs"][A]["error"] is None


def test_disco_cheio_nao_mata_o_processamento(client, fake, monkeypatch):
    add(client, A)
    add(client, B)
    real = main.save
    monkeypatch.setattr(main, "save", fail("disco cheio"))
    main.work_once()
    monkeypatch.setattr(main, "save", real)
    main.work_once()
    assert state(client)["songs"][B]["status"] == "ready"


def test_letra_que_falha_mantem_a_musica_tocavel(client, fake):
    add(client)
    main.work_once()
    fake["set"] = fake["find"] = fail("não coube")
    for url, body in ((f"/api/songs/{A}/lyrics", {"text": "la la"}), (f"/api/songs/{A}/lyrics/search", None)):
        assert client.post(url, json=body).status_code == 200
        assert "new_lyrics" not in state(client)["songs"][A]
        main.work_once()
        song = state(client)["songs"][A]
        assert song["status"] == "ready" and song["has_lyrics"] and song["error"] == "não coube"


def test_letra_so_depois_de_pronta(client):
    add(client)
    assert client.post(f"/api/songs/{A}/lyrics", json={"text": "oi"}).status_code == 409
    assert client.post(f"/api/songs/{B}/lyrics", json={"text": "oi"}).status_code == 404
    assert client.post(f"/api/songs/{A}/lyrics", json={"text": ""}).status_code == 422


def test_ajuste_da_letra_fica_salvo(client):
    add(client)
    assert client.post(f"/api/songs/{A}/offset", json={"offset": -1.5}).status_code == 200
    assert client.post(f"/api/songs/{A}/offset", json={"offset": 31}).status_code == 422
    assert json.loads((main.SONGS / A / "meta.json").read_text(encoding="utf8"))["offset"] == -1.5


# ---------- Apagar ----------

def test_limpar_biblioteca(client, fake):
    add(client, A)
    main.work_once()
    add(client, B)
    (main.SONGS / "sobra-antiga").mkdir()
    assert client.delete("/api/songs").json()["processing"] == 0
    assert state(client) == {"queue": [], "songs": {}} and list(main.SONGS.iterdir()) == []
    assert client.delete("/api/songs").status_code == 200  # limpar o que já está vazio


@pytest.mark.parametrize("asked_again", [False, True])
def test_limpar_durante_o_processamento(client, fake, asked_again):
    def process(song, folder, report):
        assert client.delete(f"/api/songs/{A}").status_code == 409
        assert client.delete("/api/songs").json()["processing"] == 1
        assert state(client)["songs"] == {}
        if asked_again:
            add(client)
        return True
    fake["process"] = process
    add(client)
    main.work_once()
    assert list(state(client)["songs"]) == ([A] if asked_again else [])
    assert (main.SONGS / A).exists() is asked_again


def test_apagar_uma_tira_da_fila(client):
    add(client, A)
    add(client, B)
    assert client.delete(f"/api/songs/{A}").status_code == 200
    assert [e["song"] for e in state(client)["queue"]] == [B]
    assert client.delete(f"/api/songs/{A}").status_code == 404


# ---------- Reabrir o app ----------

def restart():
    main.songs.clear()
    main.queue.clear()
    main.load()


def test_reabrir_mantem_fila_e_retoma_o_que_parou(client):
    add(client, A, by="Ana")
    add(client, B)
    main.songs[A]["status"] = "processing"
    main.save(main.songs[A])
    before = state(client)["queue"]
    restart()
    assert state(client)["queue"] == before and state(client)["songs"][A]["status"] == "waiting"


@pytest.mark.parametrize("junk", ["", "{", "null", "[]", '{"id": "x"}'])
def test_arquivo_estragado_nao_impede_de_abrir(client, junk):
    add(client, A)
    add(client, B)
    (main.SONGS / A / "meta.json").write_text(junk, encoding="utf8")
    restart()
    assert list(state(client)["songs"]) == [B]
    assert [e["song"] for e in state(client)["queue"]] == [B]
    main.QUEUE.write_text(junk, encoding="utf8")
    restart()
    assert state(client)["queue"] == [] and list(state(client)["songs"]) == [B]


# ---------- Busca e telas ----------

def test_busca(client, monkeypatch):
    asked = []
    monkeypatch.setattr(pipeline, "search_videos", lambda q: asked.append(q) or [])
    assert client.get("/api/search", params={"q": "   "}).json() == [] and asked == []
    client.get("/api/search", params={"q": " " + "x" * 500})
    assert asked == ["x" * 200]
    monkeypatch.setattr(pipeline, "search_videos", fail("caiu"))
    assert client.get("/api/search", params={"q": "oi"}).status_code == 502


@pytest.mark.skipif(not shutil.which("node"), reason="precisa do Node")
@pytest.mark.parametrize("page", ["index.html", "fila.html"])
def test_javascript_sem_erro_de_sintaxe(page, tmp_path):
    html = (main.STATIC / page).read_text(encoding="utf8")
    script = tmp_path / "tela.js"
    script.write_text(re.search(r"<script>(.*)</script>", html, re.S)[1], encoding="utf8")
    r = subprocess.run(["node", "--check", str(script)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
