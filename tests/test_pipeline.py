import json

import pytest
import yt_dlp

from app import lyrics, pipeline

SONG = {"id": "AAAAAAAAAAA", "title": "Teste", "channel": "Canal"}


def quiet(*args):
    pass


@pytest.fixture
def youtube(monkeypatch):
    """youtube([resposta ou erro, ...]) finge ser o yt-dlp e conta as tentativas."""
    def install(answers):
        calls = []

        class Fake:
            def __init__(self, opts):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def extract_info(self, url, download=True):
                calls.append(url)
                answer = answers[min(len(calls), len(answers)) - 1]
                if isinstance(answer, Exception):
                    raise answer
                return answer
        monkeypatch.setattr(yt_dlp, "YoutubeDL", Fake)
        monkeypatch.setattr(pipeline.time, "sleep", quiet)
        return calls
    return install


def test_403_tenta_de_novo(youtube, tmp_path):
    calls = youtube([yt_dlp.utils.DownloadError("HTTP Error 403: Forbidden"), {"artist": "X", "track": None}])
    assert pipeline.download(SONG, tmp_path, quiet) == ("X", "") and len(calls) == 2


@pytest.mark.parametrize("message, tries", [("HTTP Error 403", 3), ("Video unavailable", 1)])
def test_desiste_na_hora_certa(youtube, tmp_path, message, tries):
    calls = youtube([yt_dlp.utils.DownloadError(message)])
    with pytest.raises(yt_dlp.utils.DownloadError):
        pipeline.download(SONG, tmp_path, quiet)
    assert len(calls) == tries


def test_busca_ignora_lives_e_canais(youtube):
    youtube([{"entries": [None, {"id": "live", "duration": None}, {"id": "ok", "duration": 60, "title": None}]}])
    assert pipeline.search_videos("x") == [{"id": "ok", "title": "", "channel": "", "duration": 60}]


@pytest.mark.parametrize("error", [ConnectionError("fora do ar"), AttributeError("resposta estranha")])
def test_problema_na_letra_nao_perde_a_musica(monkeypatch, tmp_path, error):
    def broken(*args):
        raise error
    monkeypatch.setattr(pipeline, "download", lambda *a: ("", ""))
    monkeypatch.setattr(pipeline, "separate", quiet)
    monkeypatch.setattr(pipeline, "find_lyrics", broken)
    assert pipeline.process(SONG, tmp_path / "m", quiet) is False
    assert not (tmp_path / "m" / "work").exists()


def test_erro_no_download_limpa_os_temporarios(monkeypatch, tmp_path):
    def broken(*args):
        raise RuntimeError("caiu")
    monkeypatch.setattr(pipeline, "download", broken)
    with pytest.raises(RuntimeError):
        pipeline.process(SONG, tmp_path / "m", quiet)
    assert not (tmp_path / "m" / "work").exists()


def test_colar_letra(monkeypatch, tmp_path, sing):
    monkeypatch.setattr(pipeline, "load_emissions", lambda folder: sing([(2, "oi minha gente")], 8))
    pipeline.set_lyrics(tmp_path, "[Refrão]\noi minha gente", quiet)
    saved = json.loads((tmp_path / "lyrics.json").read_text(encoding="utf8"))
    assert [l["text"] for l in saved] == ["oi minha gente"]
    with pytest.raises(ValueError):
        pipeline.set_lyrics(tmp_path, "   ", quiet)
    assert json.loads((tmp_path / "lyrics.json").read_text(encoding="utf8")) == saved  # a boa não se perde


def test_sem_candidatas_nem_carrega_o_modelo(monkeypatch, tmp_path):
    monkeypatch.setattr(lyrics, "search", lambda *a: [])
    monkeypatch.setattr(lyrics, "last_voice", lambda path: 0)
    monkeypatch.setattr(pipeline, "load_emissions", lambda folder: pytest.fail("não precisava do modelo"))
    assert pipeline.find_lyrics(SONG, tmp_path, quiet) is False
