"""Minimal GPT-2 (124M) surprisal scorer using the ONNX model-zoo export + tied embeddings.
Word surprisal (bits) = sum over the word's BPE tokens of -log2 p(token | left context).
Also exposes the full next-token distribution so a distractor's surprisal in the same context can be computed.
"""
import json, regex as re, numpy as np, onnxruntime as ort, os, functools
HERE = os.path.dirname(os.path.abspath(__file__))

# ---- GPT-2 byte-level BPE (from openai/gpt-2 encoder.py) ----
def bytes_to_unicode():
    bs = list(range(ord("!"), ord("~") + 1)) + list(range(ord("¡"), ord("¬") + 1)) + list(range(ord("®"), ord("ÿ") + 1))
    cs = bs[:]; n = 0
    for b in range(2 ** 8):
        if b not in bs:
            bs.append(b); cs.append(2 ** 8 + n); n += 1
    return dict(zip(bs, [chr(c) for c in cs]))

class Encoder:
    def __init__(self):
        self.encoder = json.load(open(os.path.join(HERE, "encoder.json")))
        self.decoder = {v: k for k, v in self.encoder.items()}
        self.byte_encoder = bytes_to_unicode()
        merges = open(os.path.join(HERE, "vocab.bpe"), encoding="utf-8").read().split("\n")[1:-1]
        self.bpe_ranks = {tuple(m.split()): i for i, m in enumerate(merges)}
        self.pat = re.compile(r"""'s|'t|'re|'ve|'m|'ll|'d| ?\p{L}+| ?\p{N}+| ?[^\s\p{L}\p{N}]+|\s+(?!\S)|\s+""")
        self.cache = {}
    def bpe(self, token):
        if token in self.cache: return self.cache[token]
        word = tuple(token)
        def pairs(w): return {(w[i], w[i + 1]) for i in range(len(w) - 1)}
        ps = pairs(word)
        if not ps: return token
        while True:
            bigram = min(ps, key=lambda p: self.bpe_ranks.get(p, float("inf")))
            if bigram not in self.bpe_ranks: break
            a, b = bigram; new = []; i = 0
            while i < len(word):
                try:
                    j = word.index(a, i); new.extend(word[i:j]); i = j
                except ValueError:
                    new.extend(word[i:]); break
                if word[i] == a and i < len(word) - 1 and word[i + 1] == b:
                    new.append(a + b); i += 2
                else:
                    new.append(word[i]); i += 1
            word = tuple(new)
            if len(word) == 1: break
            ps = pairs(word)
        out = " ".join(word); self.cache[token] = out; return out
    def encode(self, text):
        ids = []
        for tok in re.findall(self.pat, text):
            tok = "".join(self.byte_encoder[b] for b in tok.encode("utf-8"))
            ids.extend(self.encoder[t] for t in self.bpe(tok).split(" "))
        return ids

@functools.lru_cache(maxsize=1)
def _model():
    sess = ort.InferenceSession(os.path.join(HERE, "gpt2-10.onnx"), providers=["CPUExecutionProvider"])
    wte = np.load(os.path.join(HERE, "wte.npy")).astype(np.float32)
    return sess, wte

def token_logprobs(ids):
    """log2 p(id_t | id_<t) for t >= 1, plus the full log2-distribution after the final token."""
    sess, wte = _model()
    x = np.array([[ids]], dtype=np.int64)
    h = sess.run(["output1"], {"input1": x})[0][0, 0]          # (T, 768)
    logits = h @ wte.T                                          # (T, V)
    logits = logits - logits.max(axis=1, keepdims=True)
    logp = logits - np.log(np.exp(logits).sum(axis=1, keepdims=True))
    logp2 = logp / np.log(2)
    tok_lp = np.array([logp2[t - 1, ids[t]] for t in range(1, len(ids))])
    return tok_lp, logp2

ENC = Encoder()
BOS = 50256   # <|endoftext|> as left context

def word_surprisals(words, alternatives=None):
    """words: list of orthographic words (space-joined sentence). alternatives: list same length, distractor
    at each position (or None). Returns list of dicts with surprisal of the real word and of the alternative
    in the same left context, both in bits, summed over BPE pieces."""
    out = []
    ctx_ids = [BOS]
    for i, w in enumerate(words):
        piece = (" " if i > 0 else "") + w
        w_ids = ENC.encode(piece)
        # score real word
        lp, _ = token_logprobs(ctx_ids + w_ids)
        s_real = float(-lp[len(ctx_ids) - 1:].sum())
        s_alt = None
        if alternatives and alternatives[i] and alternatives[i] != "x-x":
            a_ids = ENC.encode((" " if i > 0 else "") + alternatives[i])
            lpa, _ = token_logprobs(ctx_ids + a_ids)
            s_alt = float(-lpa[len(ctx_ids) - 1:].sum())
        out.append(dict(position=i + 1, word=w, surprisal=s_real, n_pieces=len(w_ids),
                        distractor=(alternatives[i] if alternatives else None), distractor_surprisal=s_alt))
        ctx_ids = ctx_ids + w_ids
    return out

if __name__ == "__main__":
    r = word_surprisals("The capital of France is Paris .".split())
    for x in r: print(x["word"], round(x["surprisal"], 2))
