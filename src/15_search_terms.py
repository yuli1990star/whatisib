"""Keyword tags for the home-page search, so readers can find papers by what their abstracts mention
without any abstract text leaving this machine.

Vocabulary: words and phrases of one to three words that appear in the titles of at least MIN_TITLES papers in the
corpus (titles are public), without stop words at either end, and not so common that they say nothing.
Tags: for each paper, the vocabulary terms that its abstract mentions and its title does not.
Only the term list and the term numbers per paper are published (data/search_terms.json -> static/map/tags.json).
"""
import json, math, re, unicodedata
from collections import Counter
from pathlib import Path
D = Path(__file__).resolve().parents[1] / "data"
MIN_TITLES, MAX_SHARE, COH, KEY = 5, 0.01, 0.2, 1.4
STOP = set("""a an the of in on for and or to from by with without at as into about across between among under over than
via vs versus is are was were be been being do does did its their his her our your this that these those it they we
new evidence case study studies analysis approach role effect effects impact impacts toward towards through some
how why what when where which who whose does not no more less most much many using use based
but well further also however thus yet still while whether there here then even very just only own same such""".split())
# generic research words: never tags on their own, and never at either end of a phrase
GEN = set("""two three one first all other up out can you us after during within beyond different multiple specific general relative
low high positive negative large small long short early past future real good make taking run line function order setting changing
changes change related non post multi potential common natural linear critical importance problem problems issues comment reply
revisited test tests testing data meta field context comparison examination examining exploring explaining investigation understanding
evaluation evaluations assessment assessing measuring measurement measures method methods approaches theoretical conceptual integrative
perspectives perspective insights view agenda literature framework determinants consequences factors factor characteristics outcomes
responses differences effectiveness moderating influences implications patterns mechanisms conditions activities activity roles response
rates rate process processes system state states group groups individual experience experiment experimental affect matter life up
building taking sources predicting estimation survey challenges paradox emergence explaining structural behavioral dynamics
quality power selection success support sharing size scale options alternative action benefits constraints ability potential
have has had results years affects affect estimate estimates link central jointly developments addressing solving motivates
translating influencing redefining reconsidering disentangling decomposing offsetting fundamental comprehensive
findings finding sample samples paper papers article research""".split())
def norm(s):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", " ", s).split()
def grams(tok):
    out = set()
    for n in (1, 2, 3):
        for i in range(len(tok) - n + 1):
            g = tok[i:i + n]
            if g[0] in STOP or g[-1] in STOP or g[0] in GEN or g[-1] in GEN or any(len(w) < 2 or w.isdigit() for w in (g[0], g[-1])): continue
            out.add(" ".join(g))
    return out
W = [json.loads(l) for l in open(D / "corpus.jsonl")]
tf = Counter()
for w in W: tf.update(grams(norm(w["title"])))
nt = len(W)
# a phrase must be a fixed expression: it accounts for a fair share of the titles that use its rarest word
# a single word must be distinctive of research titles (rare in everyday English for how often titles use it), or very common in titles
from wordfreq import zipf_frequency
def keyness(g):
    return math.log10(tf[g] / nt) - ((zipf_frequency(g, "en") or 1.0) - 9)
def cohesive(g):
    ws = g.split()
    if len(ws) == 1: return keyness(g) >= KEY or (tf[g] >= 100 and zipf_frequency(g, "en") < 5.5)
    if any(w in ("a", "an", "the") for w in ws): return False
    return tf[g] / min(tf[w] or 1 for w in ws) >= COH
vocab = sorted(g for g, n in tf.items() if n >= MIN_TITLES and n / nt <= MAX_SHARE and cohesive(g))
# drop a phrase's single words when the phrase is all that makes them meaningful? keep both: readers type single words
# places are always search terms, however rarely they appear in titles (readers search for "Kenya")
import pycountry
PLACES = set()
for c in pycountry.countries:
    for a in ("common_name", "name"):
        v = getattr(c, a, None)
        if v and "," not in v and "(" not in v: PLACES.add(" ".join(norm(v)))
PLACES |= set([s.strip() for s in """american|chinese|japanese|indian|german|french|british|korean|brazilian|mexican|russian|african|european|asian|canadian|
italian|spanish|dutch|swedish|finnish|danish|norwegian|australian|turkish|israeli|taiwanese|vietnamese|thai|indonesian|malaysian|
singaporean|philippine|filipino|pakistani|bangladeshi|nigerian|kenyan|ghanaian|ethiopian|egyptian|saudi|iranian|polish|czech|hungarian|
romanian|bulgarian|chilean|argentine|argentinian|colombian|peruvian|venezuelan|swiss|austrian|belgian|irish|portuguese|greek|arab|
scandinavian|nordic|latin america|latin american|south african|sub saharan africa|middle east|southeast asia|east asia|south asia|
central asia|central and eastern europe|eastern europe|western europe|north america|south america|caribbean|asia pacific|
asean|european union|brics|gulf|hong kong|macao|macau|taiwan|mainland china|korea|south korea|north korea|uk|usa""".replace("\n", "").split("|")])
vocab = sorted(set(vocab) | {g for g in PLACES if g and len(g.split()) <= 3})
vi = {g: k for k, g in enumerate(vocab)}
tags = {}
for w in W:
    if not w.get("abstract"): continue
    have = grams(norm(w["title"]))
    t = sorted(vi[g] for g in grams(norm(w["abstract"])) - have if g in vi)
    if t: tags[w["work_id"]] = t
json.dump({"vocab": vocab, "tags": tags}, open(D / "search_terms.json", "w"), separators=(",", ":"))
n1 = sum(1 for g in vocab if " " not in g)
print(f"vocabulary {len(vocab):,} terms ({n1:,} single words); papers tagged {len(tags):,}; "
      f"mean tags {sum(map(len, tags.values())) / max(1, len(tags)):.1f}")
