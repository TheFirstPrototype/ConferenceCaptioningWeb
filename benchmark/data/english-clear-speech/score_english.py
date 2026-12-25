#!/usr/bin/env python3
"""Strict vs adjusted WER and an error breakdown for every engine of a harness results folder.

    python3 error_breakdown.py <results-dir> <reference.txt> [--show rapid,mix] [--json out.json]

Strict WER: lower case, punctuation and fillers (uh, um) removed, nothing else. Adjusted WER: the same after counting SPELLING
VARIANTS as equal (the owner's rule, 2026-12-24): British/American spellings (counselled/counseled, grey/gray, favour/favor,
draught/draft), apostrophes (trooper's/troopers), contractions (I've/I have), titles and abbreviations (mister/mr, saint/st,
doctor/dr, et cetera/etc), informal forms (gonna/going to, wanna, kinda, sorta), numbers as digits or words (thirty/30, "fifty by seventy"/"50 x 70"),
hyphens, and words split or joined differently (tool bar/toolbar, info graphic/infographic; both sides must spell the same without spaces). NOT variants
and still errors: other word endings (touch/touched), sound-alikes (rode/wrote), different or dropped words, and respellings
(Silvia/Sylvia, plaits/plates): listed as their own class "close respelling" and are never in the adjusted score.
The list below is the whole rule; extend it in the open, not per engine.

Remaining errors are sorted into: word ending, close respelling, sound-alike (same Metaphone), dropped, added, other word, and
"garbled stretch" (6+ errors in a row, usually text out of step with the audio, not mishearing).
Needs jiwer and jellyfish (pip, in a venv).
"""
import argparse, json, re, sys
from pathlib import Path
import jiwer, jellyfish

FILLERS = {"uh", "um", "mm", "hmm", "uhm", "erm"}
CONTR = {"i've": "i have", "i'm": "i am", "i'll": "i will", "i'd": "i would", "we've": "we have", "we're": "we are", "we'll": "we will",
         "you've": "you have", "you're": "you are", "you'll": "you will", "they've": "they have", "they're": "they are",
         "they'll": "they will", "it's": "it is", "that's": "that is", "there's": "there is", "he's": "he is", "she's": "she is",
         "let's": "let us", "can't": "cannot", "won't": "will not", "don't": "do not", "doesn't": "does not", "didn't": "did not",
         "isn't": "is not", "aren't": "are not", "wasn't": "was not", "weren't": "were not", "haven't": "have not", "hasn't": "has not",
         "wouldn't": "would not", "couldn't": "could not", "shouldn't": "should not",
         # informal spellings of the same words (same idea as we're / we are)
         "gonna": "going to", "wanna": "want to", "gotta": "got to", "kinda": "kind of", "sorta": "sort of", "lemme": "let me",
         "gimme": "give me", "dunno": "do not know", "coulda": "could have", "woulda": "would have", "shoulda": "should have"}
ABBR = {"mr": "mister", "mrs": "missus", "dr": "doctor", "st": "saint", "etc": "et cetera", "ok": "okay", "o": "oh", "vs": "versus",
        "alright": "all right", "x": "by"}
UK = {"counselled": "counseled", "grey": "gray", "favour": "favor", "favourite": "favorite", "colour": "color", "honour": "honor",
      "neighbour": "neighbor", "labour": "labor", "harbour": "harbor", "humour": "humor", "draught": "draft", "encyclopaedia": "encyclopedia",
      "travelled": "traveled", "travelling": "traveling", "cancelled": "canceled", "levelled": "leveled", "labelled": "labeled",
      "programme": "program", "programmes": "programs", "centre": "center", "theatre": "theater", "metre": "meter", "litre": "liter",
      "organise": "organize", "organised": "organized", "realise": "realize", "realised": "realized", "recognise": "recognize",
      "recognised": "recognized", "analyse": "analyze", "defence": "defense", "offence": "offense", "licence": "license",
      "mum": "mom", "whisky": "whiskey", "judgement": "judgment", "ageing": "aging", "tyre": "tire", "aluminium": "aluminum",
      "behaviour": "behavior", "catalogue": "catalog", "dialogue": "dialog", "fulfil": "fulfill", "enrol": "enroll", "skilful": "skillful"}
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def spell(n):
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000: return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + spell(n % 100))
    if n < 1_000_000: return spell(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + spell(n % 1000))
    return str(n)


def tokens(text, adjusted):
    t = text.lower().replace("’", "'").replace("-", " ")
    t = re.sub(r"(?<=\d),(?=\d{3})", "", t)               # 25,000 -> 25000
    t = re.sub(r"[^a-z0-9' .]", " ", t)
    t = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", t)
    out = []
    for w in t.split():
        w = w.strip("'")
        if not w or w in FILLERS: continue
        if adjusted:
            w = CONTR.get(w, w)
            w = w.replace("'", "") if w not in CONTR.values() else w
            w = UK.get(w, w)
            m = re.fullmatch(r"(col|fav|hon|neighb|lab|harb|hum|behavi)our(s|ed|ing|ist|ists|ful|ite|ites)?", w)
            if m: w = m.group(1) + "or" + (m.group(2) or "")
            if len(w) >= 8 and re.search(r"(is(e|es|ed|ing|ation|ations))$", w) and not re.match(r"^(promis|surpris|advertis|exercis|otherwis|compris|premis|raising|rising|supervis|revis|televis|devis|improvis|disguis|enterpris|franchis|expertis|paradis)", w):
                w = re.sub(r"is(e|es|ed|ing|ation|ations)$", lambda m: "iz" + m.group(1), w)
            if re.fullmatch(r"\d+", w): w = spell(int(w))
            elif re.fullmatch(r"\d+\.\d+", w): w = " ".join(spell(int(p)) for p in w.split("."))
            w = ABBR.get(w, w)
            out += w.split()
        else:
            out.append(w)
    if adjusted:  # "all right" == "alright" == "all right", "some one"/"someone" are left as written: only the listed forms merge
        pass
    return out


def align(ref, hyp):
    o = jiwer.process_words(" ".join(ref), " ".join(hyp))
    return o, o.alignments[0]


def spacing_forgiven(chunks, ref, hyp):
    """Variant rule 2: neighbouring wrong chunks whose words spell the same once the spaces are removed
    (tool bar / toolbar, info graphic / infographic, some one / someone). Returns (set of chunk ids, error words forgiven)."""
    ids, forgiven, run = set(), 0, []
    for c in list(chunks) + [None]:
        if c is not None and c.type != "equal":
            run.append(c); continue
        if run:
            r = ref[run[0].ref_start_idx:run[-1].ref_end_idx]; h = hyp[run[0].hyp_start_idx:run[-1].hyp_end_idx]
            if r and h and "".join(r) == "".join(h):
                ids.update(id(x) for x in run); forgiven += max(len(r), len(h))
            run = []
    return ids, forgiven


def classify(chunks, ref, hyp, skip=frozenset()):
    """chunks: jiwer alignment chunks. Returns counts per class and the examples."""
    cls = {"word ending": [], "close respelling": [], "sound-alike": [], "dropped": [], "added": [], "other word": [], "garbled stretch": []}
    flat = []  # (type, refwords, hypwords)
    for c in chunks:
        if c.type == "equal": continue
        flat.append((c.type, ref[c.ref_start_idx:c.ref_end_idx], hyp[c.hyp_start_idx:c.hyp_end_idx]))
    # garbled stretch: errors with fewer than 3 matching words between them, 6+ error words in a row
    i = 0; marks = [False] * len(chunks)
    errs = [(k, c) for k, c in enumerate(chunks) if c.type != "equal"]
    runs = []; cur = []
    for k, c in enumerate(chunks):
        if c.type == "equal" and (c.ref_end_idx - c.ref_start_idx) >= 3:
            if cur: runs.append(cur); cur = []
        elif c.type != "equal": cur.append(c)
    if cur: runs.append(cur)
    garbled = set()
    for run in runs:
        n = sum(max(c.ref_end_idx - c.ref_start_idx, c.hyp_end_idx - c.hyp_start_idx) for c in run)
        if n >= 6:
            for c in run: garbled.add(id(c))
            cls["garbled stretch"].append((" ".join(ref[run[0].ref_start_idx:run[-1].ref_end_idx]), " ".join(hyp[run[0].hyp_start_idx:run[-1].hyp_end_idx]), n))
    for c in chunks:
        if c.type == "equal" or id(c) in garbled or id(c) in skip: continue
        r = ref[c.ref_start_idx:c.ref_end_idx]; h = hyp[c.hyp_start_idx:c.hyp_end_idx]
        if c.type == "delete": cls["dropped"] += [(" ".join(r), "", len(r))]
        elif c.type == "insert": cls["added"] += [(" ", " ".join(h), len(h))]
        else:
            rj, hj = " ".join(r), " ".join(h); n = max(len(r), len(h))
            if len(r) == len(h) == 1 and (rj.startswith(hj) or hj.startswith(rj)) and abs(len(rj) - len(hj)) <= 3 and min(len(rj), len(hj)) >= 2:
                cls["word ending"].append((rj, hj, n))
            elif len(r) == len(h) == 1 and len(rj) >= 5 and jellyfish.levenshtein_distance(rj, hj) <= 2 and jellyfish.metaphone(rj) == jellyfish.metaphone(hj):
                cls["close respelling"].append((rj, hj, n))
            elif jellyfish.metaphone(rj.replace(" ", "")) == jellyfish.metaphone(hj.replace(" ", "")) and rj != hj:
                cls["sound-alike"].append((rj, hj, n))
            else:
                cls["other word"].append((rj, hj, n))
    return cls


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("results"); ap.add_argument("reference")
    ap.add_argument("--show", default=""); ap.add_argument("--json", default=""); a = ap.parse_args()
    res = Path(a.results); reftext = Path(a.reference).read_text(encoding="utf-8")
    summary = {}
    for tf in sorted(res.glob("*-transcript.txt")):
        eng = tf.name[: -len("-transcript.txt")]; hyptext = tf.read_text(encoding="utf-8")
        row = {}
        for mode in ("strict", "adjusted"):
            ref, hyp = tokens(reftext, mode == "adjusted"), tokens(hyptext, mode == "adjusted")
            o, chunks = align(ref, hyp)
            skip, forgiven = spacing_forgiven(chunks, ref, hyp) if mode == "adjusted" else (frozenset(), 0)
            wer = (o.substitutions + o.deletions + o.insertions - forgiven) / max(1, len(ref))
            row[mode] = {"wer": wer, "sub": o.substitutions, "del": o.deletions, "ins": o.insertions, "ref": len(ref), "hyp": len(hyp), "spacing_forgiven": forgiven}
            if mode == "adjusted":
                cls = classify(chunks, ref, hyp, skip)
                row["classes"] = {k: sum(x[2] for x in v) for k, v in cls.items()}
                if eng in a.show.split(","): row["examples"] = {k: [(x[0], x[1]) for x in v[:40]] for k, v in cls.items()}
        summary[eng] = row
        s, ad = row["strict"], row["adjusted"]
        print(f"{eng:36} strict {100*s['wer']:5.2f}%  adjusted {100*ad['wer']:5.2f}%  (accuracy {100*(1-ad['wer']):.2f}%)  words {ad['hyp']}/{ad['ref']}  " +
              ", ".join(f"{k} {v}" for k, v in row["classes"].items() if v))
        for k, v in row.get("examples", {}).items():
            for r, h in v: print(f"      {k:16} {r!r} -> {h!r}")
    if a.json: Path(a.json).write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
