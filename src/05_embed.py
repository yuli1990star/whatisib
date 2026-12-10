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

torch.set_num_threads(os.cpu_count())
m = SentenceTransformer(os.path.join(ROOT, "models", "bge-base-en-v1.5"), device="cpu")
m.max_seq_length = 320
for s in range(0, len(ids), SIZE):
    p = os.path.join(SH, f"{s // SIZE:03d}.npy")
    if os.path.exists(p):
        continue
    t = time.time()
    e = m.encode(txt[s:s + SIZE], batch_size=32, normalize_embeddings=True)
    np.save(p, e.astype(np.float16))
    print(f"shard {s // SIZE:03d} done ({time.time() - t:.0f}s)", flush=True)
print("ALL DONE", flush=True)
