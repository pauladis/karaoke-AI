"""Busca de letras (LRCLIB) e alinhamento do texto com a voz isolada."""
import json
import re
import time
import unicodedata
import urllib.parse
import urllib.request

import soundfile as sf
import torch
import torchaudio
from torchaudio.pipelines import MMS_FA

from . import japanese

HOP = 320  # amostras por quadro do modelo, a 16 kHz
MIN_SCORE = 0.4  # sem tempos para comparar, só aceita letra bem reconhecida
# Fração das linhas em que o alinhamento concorda com os tempos do LRCLIB.
# Nos testes: letra certa de 0,43 a 0,96; letra de outra música até 0,15.
MIN_AGREEMENT = 0.3
THEME = re.compile(r"(?i)\b(ost|soundtrack|opening|ending|intro|theme( song)?|abertura|encerramento|tema|"
                   r"trilha sonora|season \d+|\d+ª temporada|temporada \d+)\b")
_model = None
_uroman = None


def plain(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def key(s):
    return re.sub(r"[\W_]+", " ", plain(s)).strip()


def clean_title(s):
    s = re.sub(r"[\(\[].*?[\)\]]", " ", s)
    s = re.sub(r"(?i)\b(ft\b\.?|feat\b\.?|part\.).*", " ", s)
    s = re.sub(r"(?i)\b(clipe|legendado|legendas?|letra|tradu[cç][aã]o|v[ií]deo|audio|áudio|official|oficial|music video|lyrics?|ao vivo|hd|4k)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip(" -|")


def foreign(text):
    """Tem letra de outro alfabeto? Sinais como ª, º e ʼ aparecem em português e inglês e não contam."""
    return any(c.isalpha() and c not in "ªºµ" and unicodedata.category(c) != "Lm"
               and "LATIN" not in unicodedata.name(c, "LATIN") for c in text)


def romanize(text):
    """Passa outros alfabetos para letras latinas, que o modelo reconhece e dá para cantar lendo."""
    global _uroman
    if not foreign(text):
        return text
    if japanese.KANA.search(text):
        parts = (re.match(r"((?:\[[^\]]*\]\s*)*)(.*)", line) for line in text.splitlines())
        return "\n".join(m[1] + japanese.romaji(m[2]) for m in parts)
    if _uroman is None:
        import uroman
        _uroman = uroman.Uroman()
    # Palavra por palavra, para não tirar os acentos do que já está no nosso alfabeto.
    return "\n".join(" ".join(_uroman.romanize_string(w) if foreign(w) else w for w in line.split(" "))
                     for line in text.splitlines())


def has_words(line):
    return bool(re.search(r"[a-z]", plain(re.sub(r"\[.*?\]", " ", line))))


def parse_lrc(synced):
    """Linhas (segundo, texto) em ordem. Uma linha com vários tempos se repete em cada um."""
    rows = []
    for stamps, text in re.findall(r"^((?:\[\d+:\d+(?:\.\d+)?\][ \t]*)+)(.*)$", synced, re.M):
        text = " ".join(re.sub(r"<\d+:[\d.]+>", " ", text).split())  # tempos por palavra
        if has_words(text):
            rows += [(int(m) * 60 + float(s), text) for m, s in re.findall(r"(\d+):([\d.]+)", stamps)]
    return sorted(rows, key=lambda r: r[0])


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.load(r)
        except (OSError, ValueError):
            if attempt:
                raise
            time.sleep(2)


def query_text(s):
    s = plain(s) if s.isascii() or not re.search(r"[^\u0000-\u024f]", s) else s
    return re.sub(r"[\W_]+", " ", s).strip()


def search(title, channel="", artist="", track="", query="", voice_end=0):
    """Candidatas (texto, tempos ou None, se foi convertida de outro alfabeto, se é bem identificada) cujo nome da música aparece no título do vídeo."""
    base = clean_title(title)
    author = key(re.sub(r"(?i)( - topic|vevo)$", "", channel))
    queries = [f"{track} {artist}" if track else "", base, "" if author in key(base) else f"{base} {author}", query]
    # Em abertura de série, o título traz o nome da série, e não o da música.
    show = key(THEME.sub(" ", base)) if THEME.search(base) else ""
    if show:
        queries += [show, f"theme from {show}"]
    # Títulos de vídeo trazem sobras; cada pedaço também é tentado sozinho.
    queries += [p for p in re.split(r"\s[-–—|/]\s|[|\"“”【】]", base) if len(key(p)) > 3]
    queries += [p for p in re.findall(r"[「『](.+?)[」』]", base)]
    queries = list(dict.fromkeys(query_text(q) for q in queries if key(q)))
    haystack = f" {key(title)} {key(track)} "
    joined = haystack.replace(" ", "")  # "Butter-Fly" e "Butterfly" são o mesmo nome
    found, errors = {}, 0

    def keep(name, text, times, converted, known):
        old = found.get(name)
        found[name] = (*old[:3], old[3] or known) if old else (text, times, converted, known)

    for q in queries:
        url = "https://lrclib.net/api/search?" + urllib.parse.urlencode({"q": q})
        try:
            rows = fetch(url)
        except (OSError, ValueError):
            errors += 1
            continue
        for row in rows:
            name, original = key(clean_title(row.get("trackName") or "")), row.get("plainLyrics") or ""
            text = romanize(original)
            converted = text != original and japanese.MARK not in text
            # O artista está no vídeo, ou a letra diz ser o tema da série buscada.
            credit, full = key(row.get("artistName") or ""), key(row.get("trackName") or "")
            known = bool(credit) and f" {credit} " in f" {key(title)} {key(channel)} {key(artist)} "
            known = known or bool(show) and (f"theme from {show}" in full or full.startswith(f"{show} theme"))
            same = f" {name} " in haystack or (len(name) > 5 and name.replace(" ", "") in joined)
            about = key(f"{row.get('trackName')} {row.get('albumName')}")
            same = same or (show and f" {show} " in f" {about} ")
            if name and same and text.strip():
                timed = parse_lrc(romanize(row.get("syncedLyrics") or ""))
                if timed:
                    times, text = [t for t, _ in timed], "\n".join(t for _, t in timed)
                    keep((key(text), round(times[0]), round(times[-1])), text, times, converted, known)
                    if voice_end and times[-1] > voice_end * 1.3:  # vídeo com versão curta: tenta só o começo da letra
                        n = sum(t < voice_end - 1 for t in times)
                        if n:
                            short = "\n".join(t for _, t in timed[:n])
                            keep((key(short), round(times[0]), n), short, times[:n], converted, known)
                else:
                    keep(key(text), text, None, converted, known)
    if errors and not found:
        raise ConnectionError("O serviço de letras não respondeu. Tente de novo daqui a pouco")
    return list(found.values())


def last_voice(vocals):
    """Segundo em que a voz termina."""
    x, sr = sf.read(vocals, dtype="float32", always_2d=True)
    x = torch.from_numpy(x).mean(1)
    level = x[:len(x) // sr * sr].reshape(-1, sr).square().mean(1).sqrt()
    loud = (level > 0.01).nonzero()  # -40 dB
    return int(loud[-1]) + 1 if len(loud) else 0


def emissions(vocals):
    """Probabilidade de cada letra em cada quadro. É a parte lenta; o resultado é reaproveitado."""
    global _model
    if _model is None:
        _model = MMS_FA.get_model(with_star=True).eval()
    x, sr = sf.read(vocals, dtype="float32", always_2d=True)
    wav = torchaudio.functional.resample(torch.from_numpy(x).mean(1), sr, 16000)
    win, ctx = 30 * 16000, 5 * 16000
    parts = []
    with torch.inference_mode():
        for s in range(0, len(wav), win):
            a, b, end = max(0, s - ctx), min(len(wav), s + win + ctx), min(len(wav), s + win)
            if end - s < HOP * 4:
                break
            e = _model(wav[a:b][None])[0][0]
            i = (s - a) // HOP
            parts.append(e[i:i + (end - s) // HOP])
    return torch.cat(parts)


def align(em, text):
    """Devolve (linhas com tempo por palavra, nota média, nota total) ou None se não couber."""
    vocab = MMS_FA.get_dict()
    text = romanize(text)
    toks, lines = [], []
    for raw in text.splitlines():
        raw = re.sub(r"\[.*?\]", " ", raw).strip()
        words, new, loose = [], [vocab["*"]], ""  # "*" absorve voz que não está na letra
        for w in raw.split():
            ids = [vocab[c] for c in re.sub(r"[^a-z']", "", plain(w)) if c in vocab]
            if ids:
                a = len(toks) + len(new)
                words.append((loose + w, a, a + len(ids)))
                new += ids
                loose = ""
            elif words:  # número ou sinal não tem som para o modelo: acende junto com a palavra vizinha
                words[-1] = (f"{words[-1][0]} {w}", *words[-1][1:])
            else:
                loose += w + " "
        if words:
            toks += new
            lines.append((raw, words))
    if not lines:
        return None
    try:
        path, probs = torchaudio.functional.forced_align(em[None], torch.tensor([toks]), blank=0)
    except RuntimeError:  # letra longa demais para o áudio
        return None
    spans = torchaudio.functional.merge_tokens(path[0], probs[0].exp())
    sec, out, scores = HOP / 16000, [], []
    for raw, words in lines:
        ws = []
        for w, a, b in words:
            score = sum(s.score for s in spans[a:b]) / (b - a)
            scores.append(score)
            ws.append({"w": w, "start": round(spans[a].start * sec, 2),
                       "end": round(spans[b - 1].end * sec, 2), "score": round(score, 2)})
        for w in ws:
            w["w"] = " ".join(japanese.brazilian(part) for part in w["w"].split())
        raw = " ".join(w["w"] for w in ws) if japanese.MARK in raw else raw
        out.append({"text": raw, "start": ws[0]["start"], "end": ws[-1]["end"], "words": ws})
    # No total, palavra certa soma e palavra errada subtrai: evita letra incompleta ou com sobras.
    return out, sum(scores) / len(scores), sum(s - 0.2 for s in scores)


def compare(lines, times):
    """Deslocamento entre a letra pronta e o clipe, e a fração de linhas que concorda com ele."""
    if not times or len(times) != len(lines):
        return 0, None
    diffs = [l["start"] - t for l, t in zip(lines, times)]
    near = lambda o: sum(abs(d - o) < 0.6 for d in diffs)
    offset = max(diffs, key=near)
    return offset, near(offset) / len(diffs)


def fits(lines, score, agreement, known):
    """Diz se a letra é mesmo dessa música, e não parecida por acaso."""
    if score >= MIN_SCORE:
        return True
    agreement = agreement or 0
    matches = round(agreement * len(lines))
    if len(lines) < 20:  # com poucas linhas, letra errada chega a acertar 6 em 9 por acaso
        need, share = (5, 0.5) if known else (7, 0.7)
        return score >= 0.15 and matches >= need and agreement >= share
    return agreement >= MIN_AGREEMENT and (score >= 0.15 or matches >= 20)


def repair(lines, times, offset):
    """Linhas mal reconhecidas e fora do lugar passam a usar o tempo da letra pronta."""
    fixed = 0
    for i, l in enumerate(lines):
        start = max(0, times[i] + offset)
        score = sum(w["score"] for w in l["words"]) / len(l["words"])
        if abs(l["start"] - start) < 1 or score >= MIN_SCORE:
            continue
        limit = times[i + 1] + offset if i + 1 < len(lines) else start + 5
        step = max(0.05, min((limit - start) * 0.9 / len(l["words"]), 0.6))
        for k, w in enumerate(l["words"]):
            w["start"], w["end"] = round(start + k * step, 2), round(start + (k + 1) * step, 2)
        l["start"], l["end"] = l["words"][0]["start"], l["words"][-1]["end"]
        fixed += 1
    lines.sort(key=lambda l: l["start"])
    return fixed


def best(em, candidates):
    """Linhas da candidata que melhor combina com a voz, ou None."""
    top, choice = 0, None
    for text, times, converted, known in candidates:
        result = align(em, text)
        if not result:
            continue
        lines, score, total = result
        offset, agreement = compare(lines, times)
        if not fits(lines, score, agreement, known):
            continue
        rank = max(total, 1) * (0.5 + (0.5 if agreement is None else agreement))
        if converted:  # entre iguais, prefere a letra que alguém já escreveu no nosso alfabeto
            rank *= 0.8
        if known:
            rank *= 1.5
        if rank > top:
            top, choice = rank, (lines, times, offset, agreement, score)
    if not choice:
        return None
    lines, times, offset, agreement, score = choice
    # Tempos prontos são confiáveis se é a mesma gravação, ou melhores que uma voz mal reconhecida.
    if agreement and agreement >= (0.6 if score >= MIN_SCORE else MIN_AGREEMENT):
        repair(lines, times, offset)
    return lines
