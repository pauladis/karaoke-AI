import math

import pytest
import soundfile as sf
import torch

from app import lyrics as L
from app.japanese import MARK

SONG = ["Quando eu digo que deixei de te amar", "É porque eu te amo", "Eu tenho medo de te dar meu coração",
        "E confessar que eu estou em tuas mãos", "Mas não posso imaginar", "O que vai ser de mim",
        "Se eu te perder um dia", "Eu me afasto e me defendo de você", "Mas depois me entrego",
        "Faço tipo falo coisas que eu não sou"]
OTHER = ["Todos os dias quando acordo", "Não tenho mais o tempo que passou", "Mas tenho muito tempo",
         "Temos todo o tempo do mundo", "Antes de dormir", "Lembro e esqueço como foi o dia",
         "Sempre em frente", "Não temos tempo a perder", "Nosso suor sagrado", "É bem mais belo"]
TIMES = [3.0 + 4 * i for i in range(10)]


def row(name="Evidências", artist="Chitãozinho & Xororó", lines=SONG, times=TIMES, album="", plain=None):
    synced = "\n".join(f"[{int(t // 60):02}:{t % 60:05.2f}] {l}" for t, l in zip(times, lines)) if times else None
    return {"trackName": name, "artistName": artist, "albumName": album, "syncedLyrics": synced,
            "plainLyrics": plain if plain is not None else "\n".join(lines)}


@pytest.fixture
def lrclib(monkeypatch):
    """lrclib(linhas) finge ser o serviço de letras e guarda o que foi pesquisado."""
    def install(rows):
        asked = []

        def fetch(url):
            asked.append(L.urllib.parse.parse_qs(url.split("?")[1])["q"][0])
            result = rows(asked[-1]) if callable(rows) else rows
            if isinstance(result, Exception):
                raise result
            return result
        monkeypatch.setattr(L, "fetch", fetch)
        return asked
    return install


# ---------- Títulos ----------

@pytest.mark.parametrize("title, expected", [
    ("Cyndi Lauper - Time After Time (Official HD Video)", "Cyndi Lauper - Time After Time"),
    ("ANAVITÓRIA - Trevo (Tu) ft. Tiago Iorc", "ANAVITÓRIA - Trevo"),
    ("Boate Azul [Ao Vivo]", "Boate Azul"),
    ("Só Hoje part. Fulano", "Só Hoje"),
    ("", ""),
])
def test_limpa_o_titulo(title, expected):
    assert L.clean_title(title) == expected


def test_part_no_nome_da_musica_nao_e_participacao():
    assert L.clean_title("Jodi Benson - Part of Your World") == "Jodi Benson - Part of Your World"


# ---------- Alfabetos ----------

@pytest.mark.parametrize("text", [
    "So no one told you life was gonna be this way", "¿Dónde está el corazón? Mañana, niño",
    "Não dá pra esconder, você é minha paixão", "Estava na 5ª série, nº 1 da turma, não é?",
    "I donʼt know why, voilà",
])
def test_ingles_espanhol_e_portugues_ficam_no_original(text):
    assert L.romanize(text) == text


def test_uma_palavra_estrangeira_nao_tira_os_acentos_do_resto():
    assert L.romanize("Não é só coração, Привет").startswith("Não é só coração, ")


def test_outros_alfabetos_viram_letras_latinas():
    assert L.romanize("Привет мир").isascii()
    assert L.romanize("तुनक तुनक") == "tunak tunak"


def test_japones_preserva_o_tempo_da_linha():
    (at, text), = L.parse_lrc(L.romanize("[00:12.34] 蝶になって"))
    assert at == 12.34 and MARK in text


# ---------- LRC ----------

def test_lrc_ignora_linhas_sem_letra():
    lrc = "[ar:Fulano]\r\n[00:01.00] Oi\r\n[00:02.00] \r\n[00:03.00] ♪\r\n[01:04] [Refrão] Tchau\r\n"
    assert L.parse_lrc(lrc) == [(1.0, "Oi"), (64.0, "[Refrão] Tchau")]


def test_lrc_com_varios_tempos_repete_a_linha():
    assert L.parse_lrc("[00:10.00][00:30.00] Refrão\n[00:20.00] Verso") == \
        [(10.0, "Refrão"), (20.0, "Verso"), (30.0, "Refrão")]


def test_lrc_pausa_nao_repete_a_linha_seguinte():
    assert L.parse_lrc("[00:05.00] \n[00:10.00]\n[00:20.00] Oi") == [(20.0, "Oi")]


def test_lrc_com_tempo_por_palavra_nao_mostra_as_marcas():
    assert L.parse_lrc("[00:10.00] <00:10.00> Oi <00:10.50> gente") == [(10.0, "Oi gente")]


# ---------- Alinhamento ----------

def test_alinha_cada_linha_no_segundo_certo(sing):
    lines, score, _ = L.align(sing(list(zip(TIMES, SONG)), 50), "\n".join(SONG))
    assert [l["text"] for l in lines] == SONG
    assert all(abs(l["start"] - t) < 0.1 for l, t in zip(lines, TIMES))
    assert score > 0.8
    assert all(w["start"] <= w["end"] for l in lines for w in l["words"])


def test_numeros_continuam_na_tela(sing):
    lines, _, _ = L.align(sing([(1, "balões no céu"), (4, "tenho anos")], 10), "99 balões no céu\ntenho 18 anos")
    shown = [" ".join(w["w"] for w in l["words"]) for l in lines]
    assert shown == ["99 balões no céu", "tenho 18 anos"]


def test_marcacoes_como_refrao_nao_sao_cantadas(sing):
    lines, _, _ = L.align(sing([(1, "oi gente")], 5), "[Refrão]\noi gente\n\n   \n♪\n")
    assert [l["text"] for l in lines] == ["oi gente"]


@pytest.mark.parametrize("text", ["", "   \n\n", "123\n!!!", "♪ ♪"])
def test_letra_sem_palavras(sing, text):
    assert L.align(sing([], 5), text) is None


def test_letra_que_nao_cabe_no_audio(sing):
    assert L.align(sing([], 1), "palavra " * 500) is None


def test_japones_aparece_abrasileirado(sing):
    lines, _, _ = L.align(sing([(1, "chou ni natte")], 5), "蝶になって")
    assert lines[0]["text"] == "tchô ni nattê" == " ".join(w["w"] for w in lines[0]["words"])


# ---------- Escolha da letra ----------

def test_aceita_a_certa_e_recusa_a_errada(sing):
    em = sing(list(zip(TIMES, SONG)), 50)
    right, wrong = ("\n".join(SONG), TIMES, False, False), ("\n".join(OTHER), TIMES, False, False)
    assert L.best(em, [wrong, right])[0]["text"] == SONG[0]
    assert L.best(em, [wrong]) is None
    assert L.best(em, []) is None


def test_silencio_nao_aceita_letra(sing):
    assert L.best(sing([], 50), [("\n".join(SONG), TIMES, False, True)]) is None


def test_prefere_a_letra_completa(sing):
    em = sing(list(zip(TIMES, SONG)), 50)
    half = ("\n".join(SONG[:5]), TIMES[:5], False, False)
    assert len(L.best(em, [half, ("\n".join(SONG), TIMES, False, False)])) == len(SONG)


def test_tempo_adiantado_do_lrclib_nao_muda_o_resultado(sing):
    em = sing(list(zip(TIMES, SONG)), 50)
    lines = L.best(em, [("\n".join(SONG), [t - 2.5 for t in TIMES], False, False)])
    assert all(abs(l["start"] - t) < 0.1 for l, t in zip(lines, TIMES))


def fake_lines(n):
    return [{"start": i, "words": []} for i in range(n)]


@pytest.mark.parametrize("n, score, agreement, known, ok", [
    (3, 0.16, 0.67, False, False),   # Friends: 2 de 3 linhas bateram por acaso
    (9, 0.19, 0.67, False, False),   # Time After Time no clipe de Friends
    (10, 0.208, 0.6, True, True),    # tema de Friends, bem identificado
    (10, 0.208, 0.6, False, False),
    (11, 0.29, 1.0, False, True),    # Butter-Fly, versão curta
    (53, 0.27, 0.75, False, True),   # Time After Time
    (127, 0.12, 0.33, False, True),  # Tunak Tunak Tun
    (53, 0.12, 0.15, False, False),
    (40, 0.5, None, False, True),    # sem tempos, mas voz bem reconhecida
    (40, 0.3, None, True, False),
])
def test_casos_reais_de_aceitar_ou_recusar(n, score, agreement, known, ok):
    assert L.fits(fake_lines(n), score, agreement, known) is ok


def test_compare_sem_tempos_ou_com_tamanho_diferente():
    assert L.compare(fake_lines(3), None) == (0, None)
    assert L.compare(fake_lines(3), [1, 2]) == (0, None)


def test_linha_mal_reconhecida_usa_o_tempo_pronto():
    def line(start, score):
        return {"start": start, "end": start + 1, "words": [{"w": "a", "start": start, "end": start + 1, "score": score}] * 1}
    lines = [line(1, 0.9), line(50, 0.05), line(9, 0.9), line(20, 0.9)]
    assert L.repair(lines, [0, 4, 8, 12], 1) == 1
    assert [l["start"] for l in lines] == [1, 5, 9, 20]  # a bem reconhecida em 20 não é mexida


# ---------- Busca de letras ----------

def test_busca_filtra_musicas_com_outro_nome(lrclib):
    lrclib([row(), row(name="Fio de Cabelo", lines=OTHER)])
    found = L.search("Chitãozinho & Xororó - Evidências", "Chitãozinho & Xororó")
    assert len(found) == 1 and found[0][0].startswith("Quando") and found[0][3] is True


def test_busca_junta_repetidas(lrclib):
    lrclib([row(), row(), row(artist="Outro")])
    assert len(L.search("Evidências")) == 1


def test_hifen_no_nome_nao_atrapalha(lrclib):
    lrclib([row(name="Butterfly")])
    assert L.search("Digimon - Butter-Fly")


def test_nome_curto_nao_casa_com_pedaco_de_palavra(lrclib):
    lrclib([row(name="Amo")])
    assert L.search("Camões - Lusíadas") == []


def test_abertura_de_serie_acha_o_tema(lrclib):
    asked = lrclib([row(name='I\'ll Be There for You (Theme From "Friends")', artist="The Rembrandts")])
    found = L.search("Friends - Opening Season 1", "Alguém")
    assert "theme from friends" in asked and found[0][3] is True


def test_musica_homonima_da_serie_nao_e_bem_identificada(lrclib):
    lrclib([row(name="Friends", artist="Aiko Nakano")])
    assert L.search("Friends - Opening Season 1", "Alguém")[0][3] is False


def test_video_curto_corta_a_letra(lrclib):
    lrclib([row()])
    sizes = sorted(len(times) for _, times, _, _ in L.search("Evidências", voice_end=20))
    assert sizes == [4, 10]


def test_registros_incompletos_nao_derrubam_a_busca(lrclib):
    empty = {"trackName": None, "artistName": None, "albumName": None, "plainLyrics": None, "syncedLyrics": None}
    lrclib([empty, {}, row(plain="", times=None), row()])
    assert len(L.search("Evidências")) == 1


@pytest.mark.parametrize("title", ["", "!!!", "()", "Opening", "(Official Video)"])
def test_titulos_estranhos(lrclib, title):
    lrclib([])
    assert L.search(title) == []


def test_servico_fora_do_ar_e_diferente_de_nao_achar(lrclib):
    lrclib(OSError("fora"))
    with pytest.raises(ConnectionError):
        L.search("Evidências")
    lrclib([])
    assert L.search("Evidências") == []


def test_uma_pesquisa_falha_e_outra_acha(lrclib):
    calls = []
    lrclib(lambda q: calls.append(q) or (OSError() if len(calls) == 1 else [row()]))
    assert L.search("Chitãozinho & Xororó - Evidências")


# ---------- Áudio ----------

def tone(path, pieces, sr=8000):
    parts = [torch.sin(torch.arange(int(s * sr)) * 2 * math.pi * 220 / sr) * vol for s, vol in pieces]
    sf.write(path, torch.cat(parts).numpy(), sr)
    return path


def test_fim_da_voz(tmp_path):
    assert L.last_voice(tone(tmp_path / "a.flac", [(3, 0.5), (4, 0)])) == 3
    assert L.last_voice(tone(tmp_path / "b.flac", [(5, 0)])) == 0
    assert L.last_voice(tone(tmp_path / "c.flac", [(0.4, 0.5)])) == 0
