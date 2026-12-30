"""Os testes usam uma biblioteca temporária e não têm acesso à internet nem aos modelos de IA."""
import atexit
import os
import shutil
import socket
import tempfile

os.environ["KARAOKE_DATA"] = tempfile.mkdtemp(prefix="karaoke-teste-")  # antes de importar o app
atexit.register(shutil.rmtree, os.environ["KARAOKE_DATA"], ignore_errors=True)

import pytest
import torch
from fastapi.testclient import TestClient
from torchaudio.pipelines import MMS_FA

from app import lyrics, main

VOCAB = MMS_FA.get_dict()


@pytest.fixture(autouse=True)
def isolated(monkeypatch):
    assert main.DATA != main.ROOT / "data", "os testes não podem tocar na biblioteca de verdade"

    def blocked(self, address, *args):
        if self.type == socket.SOCK_STREAM and address[0] not in ("127.0.0.1", "::1"):
            raise AssertionError(f"teste tentou acessar a internet: {address}")
        return connect(self, address, *args)

    connect = socket.socket.connect
    monkeypatch.setattr(socket.socket, "connect", blocked)
    main.songs.clear()
    main.queue.clear()
    for folder in main.SONGS.iterdir():
        main.remove_folder(folder)
    main.QUEUE.unlink(missing_ok=True)


def browser(ip="127.0.0.1", host="localhost"):
    return TestClient(main.app, base_url=f"http://{host}", client=(ip, 5000), raise_server_exceptions=False)


@pytest.fixture
def client():
    return browser()


@pytest.fixture
def sing():
    """Simula o que o modelo de voz ouviria: sing([(segundo, "frase"), ...], duração)."""
    def build(lines, seconds, clarity=0.9):
        frames = int(seconds * 16000 / lyrics.HOP)
        probs = torch.full((frames, 29), 0.1 / 27)
        probs[:, 0] = 0.9
        for start, text in lines:
            at = int(start * 16000 / lyrics.HOP)
            for c in lyrics.plain(text):
                if c in VOCAB and c not in "-*":
                    probs[at] = (1 - clarity) / 27
                    probs[at, VOCAB[c]] = clarity
                    at += 2
                else:
                    at += 4
        logs = probs.log()
        logs[:, VOCAB["*"]] = 0  # igual ao modelo: o "*" aceita qualquer som
        return logs
    return build
