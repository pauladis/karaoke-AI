import pytest

from app import japanese
from app.japanese import MARK, brazilian


@pytest.mark.parametrize("romaji, leitura", [
    ("chou", "tchô"), ("natte", "nattê"), ("kaze", "kazê"), ("ikou", "ikô"), ("itoshii", "itoxí"),
    ("hi", "rri"), ("ji", "dji"), ("tsubasa", "tsubassa"), ("yume", "iumê"), ("wo", "ô"), ("ni", "ni"),
    ("matchi", "matchi"), ("isshou", "ixô"), ("gokigen", "gokiguen"), ("senpai", "sempai"),
])
def test_grafia_brasileira(romaji, leitura):
    assert brazilian(MARK + romaji) == leitura


def test_pontuacao_nao_esconde_o_fim_da_palavra():
    assert brazilian(MARK + "natte,") == "nattê,"
    assert brazilian(MARK + "darou!") == "darô!"
    assert brazilian(MARK + "no…") == "nô…"


def test_palavra_que_nao_e_japonesa_fica_como_esta():
    for word in ("change", "Hello", "coração", "niño"):
        assert brazilian(word) == word


def test_trecho_em_ingles_no_meio_do_japones():
    line = japanese.romaji("きっと飛べるさ On My Love")
    assert " ".join(brazilian(w) for w in line.split()) == "kittô toberu sa On My Love"
