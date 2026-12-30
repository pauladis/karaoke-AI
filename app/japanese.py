"""Letra japonesa em letras latinas, com grafia que um brasileiro lê e acerta o som."""
import re

MARK = "\u2060"  # caractere invisível: a palavra veio do japonês e será abrasileirada ao exibir
KANA = re.compile(r"[\u3040-\u30ff]")
RUN = re.compile(r"[\u3005-\u30ff\u3400-\u9fff\uff66-\uff9f]+")
_katsu = None

SOUNDS = [
    (r"tch|cch", "TX"), (r"ssh", "X"), (r"ch", "TX"), (r"sh", "X"), (r"j+", "DJ"), (r"ts", "TS"),
    (r"h", "RR"), (r"w(?=a)", "U"), (r"w", ""), (r"g(?=[ei])", "GU"),
    (r"(?<=[aeiou])s(?=[aeiou])", "SS"),  # um "s" sozinho entre vogais soaria como "z"
    (r"y", "I"), (r"n(?=[pb])", "M"),
    (r"o[ou]", "Ô"), (r"ei|ee", "Ê"), (r"uu", "Ú"), (r"aa", "Á"), (r"ii", "Í"),
    (r"e(?![a-z])", "Ê"), (r"o(?![a-z])", "Ô"),  # no fim da palavra, "e" e "o" soariam como "i" e "u"
]
SOUND = re.compile("|".join(f"({p})" for p, _ in SOUNDS))


def romaji(line):
    """Troca só os trechos em japonês; o que já está em inglês fica como está."""
    global _katsu
    if _katsu is None:
        import cutlet
        _katsu = cutlet.Cutlet(use_foreign_spelling=False)

    def convert(m):
        words = _katsu.romaji(m[0], capitalize=False).split()
        return " " + " ".join(MARK + w for w in words) + " "

    return re.sub(r" +", " ", RUN.sub(convert, line)).strip()


def brazilian(word):
    if not word.startswith(MARK):
        return word
    word = word[len(MARK):].lower()
    return SOUND.sub(lambda m: SOUNDS[m.lastindex - 1][1].lower(), word).replace("tx", "tch")
