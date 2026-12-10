#!/usr/bin/env python3
"""
Step 3: embed title + abstract with BGE-base (BAAI/bge-base-en-v1.5, MIT).

Resumable: writes shards of 2,000 papers to data/emb_shards/ and skips
shards that already exist, so a stopped run picks up where it left off.
max_seq_length 320 tokens covers the large majority of abstracts in full.
Embeddings are L2-normalised, so cosine similarity is a dot product.
"""
import json, os, sys, time
import numpy as np, torch
from sentence_transformers import SentenceTransformer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SH = os.path.join(ROOT, "data", "emb_shards"); os.makedirs(SH, exist_ok=True)
SIZE = 2000

ids, txt = [], []
for l in open(os.path.join(ROOT, "data", "corpus.jsonl")):
    r = json.loads(l)
    if r["abstract"]:
        ids.append(r["work_id"]); txt.append(r["title"].strip() + ". " + r["abstract"].strip())
json.dump(ids, open(os.path.join(ROOT, "data", "emb_ids.json"), "w"))
print(f"{len(ids)} papers to embed", flush=True)

# Keyed by work id: vectors already computed (old shards plus the id list they were written with) are reused,
# only new papers are embedded, then the shards are rewritten in the current corpus order.
old_ids_f = os.path.join(ROOT, "data", "emb_ids_prev.json")
have = {}
if os.path.exists(old_ids_f):
    old_ids = json.load(open(old_ids_f))
    shards = sorted(f for f in os.listdir(SH) if f.endswith(".npy"))
    old = np.concatenate([np.load(os.path.join(SH, f)) for f in shards]) if shards else np.zeros((0, 768), np.float16)
    have = {w: old[k] for k, w in enumerate(old_ids[:len(old)])}
todo = [k for k, w in enumerate(ids) if w not in have]
print(f"{len(ids) - len(todo)} reused, {len(todo)} to embed", flush=True)
torch.set_num_threads(os.cpu_count())
m = SentenceTransformer(os.path.join(ROOT, "models", "bge-base-en-v1.5"), device="cpu")
m.max_seq_length = 320
if todo:
    e = m.encode([txt[k] for k in todo], batch_size=32, normalize_embeddings=True).astype(np.float16)
    for k, v in zip(todo, e): have[ids[k]] = v
allv = np.stack([have[w] for w in ids])
for f in os.listdir(SH): os.remove(os.path.join(SH, f))
for s in range(0, len(ids), SIZE):
    np.save(os.path.join(SH, f"{s // SIZE:03d}.npy"), allv[s:s + SIZE])
json.dump(ids, open(old_ids_f, "w"))
print("ALL DONE", flush=True)
