"""Busca de letras (LRCLIB) e alinhamento do texto com a voz isolada."""
import json
import re
import unicodedata
import urllib.parse
import urllib.request

import soundfile as sf
import torch
import torchaudio
from torchaudio.pipelines import MMS_FA

HOP = 320  # amostras por quadro do modelo, a 16 kHz
MIN_SCORE = 0.4  # sem tempos para comparar, só aceita letra bem reconhecida
# Fração das linhas em que o alinhamento concorda com os tempos do LRCLIB.
# Nos testes: letra certa de 0,43 a 0,96; letra de outra música até 0,15.
MIN_AGREEMENT = 0.3
_model = None


def plain(s):
    s = unicodedata.normalize("NFD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def key(s):
    return re.sub(r"[^a-z0-9]+", " ", plain(s)).strip()


def clean_title(s):
    s = re.sub(r"[\(\[].*?[\)\]]", " ", s)
    s = re.sub(r"(?i)\b(ft|feat|part)\b\.?.*", " ", s)
    s = re.sub(r"(?i)\b(clipe|v[ií]deo|audio|áudio|official|oficial|music video|lyrics?|ao vivo|legendado|hd|4k)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip(" -|")


def has_words(line):
    return bool(re.search(r"[a-z]", plain(re.sub(r"\[.*?\]", " ", line))))


def parse_lrc(synced):
    rows = re.findall(r"^\[(\d+):([\d.]+)\] *(.*)$", synced, re.M)
    return [(int(m) * 60 + float(s), t.strip()) for m, s, t in rows if has_words(t)]


def search(title, channel="", artist="", track=""):
    """Candidatas (texto, tempos das linhas ou None) cujo nome da música aparece no título do vídeo."""
    base = clean_title(title)
    author = key(re.sub(r"(?i)( - topic|vevo)$", "", channel))
    queries = [f"{track} {artist}" if track else "", base, "" if author in key(base) else f"{base} {author}"]
    queries = list(dict.fromkeys(key(q) for q in queries if key(q)))
    haystack = f" {key(title)} {key(track)} "
    found, errors = {}, 0
    for q in queries:
        url = "https://lrclib.net/api/search?" + urllib.parse.urlencode({"q": q})
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                rows = json.load(r)
        except (OSError, ValueError):
            errors += 1
            continue
        for row in rows:
            name, text = key(clean_title(row.get("trackName") or "")), row.get("plainLyrics") or ""
            if name and f" {name} " in haystack and text.strip():
                timed = parse_lrc(row.get("syncedLyrics") or "")
                if timed:
                    times, text = [t for t, _ in timed], "\n".join(t for _, t in timed)
                    found.setdefault((key(text), round(times[0]), round(times[-1])), (text, times))
                else:
                    found.setdefault(key(text), (text, None))
    if errors == len(queries):
        raise ConnectionError("LRCLIB fora do ar")
    return list(found.values())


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
    toks, lines = [], []
    for raw in text.splitlines():
        raw = re.sub(r"\[.*?\]", " ", raw).strip()
        words, new = [], [vocab["*"]]  # "*" absorve voz que não está na letra
        for w in raw.split():
            ids = [vocab[c] for c in re.sub(r"[^a-z']", "", plain(w)) if c in vocab]
            if ids:
                a = len(toks) + len(new)
                words.append((w, a, a + len(ids)))
                new += ids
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
    for text, times in candidates:
        result = align(em, text)
        if not result:
            continue
        lines, score, total = result
        offset, agreement = compare(lines, times)
        if score < MIN_SCORE and (agreement or 0) < MIN_AGREEMENT:
            continue
        rank = max(total, 1) * (0.5 + (0.5 if agreement is None else agreement))
        if rank > top:
            top, choice = rank, (lines, times, offset, agreement)
    if not choice:
        return None
    lines, times, offset, agreement = choice
    if agreement and agreement >= 0.6:  # mesma gravação: os tempos prontos são confiáveis
        repair(lines, times, offset)
    return lines
