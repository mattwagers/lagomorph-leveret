#!/usr/bin/env python3
"""GPT-2 A-maze generation on exact whitespace-delimited source tokens.

Uses wordfreq Zipf frequencies and dictionary-validated, single GPT-2-token
English distractors. Internal BPE tokenization never changes output sentences.
All word surprisals sum BPE surprisals (bits); candidate scores are exact because
candidates are a single leading-space BPE token. Does not read templates.
"""
import argparse, csv, hashlib, json, math, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / '.amaze-deps'))

def read(path):
    with open(path, newline='') as f:
        return list(csv.DictReader(f))

def write(path, rows, fields):
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--outdir', type=Path, default=HERE/'out/amaze')
    ap.add_argument('--model', default='gpt2')
    ap.add_argument('--min-bits', type=float, default=18)
    ap.add_argument('--min-delta', type=float, default=8)
    ap.add_argument('--limit', type=int, help='Smoke test only: first N strings per input')
    ap.add_argument('--threads', type=int, default=4)
    args = ap.parse_args()
    import torch
    import transformers
    from transformers import AutoTokenizer, AutoModelForCausalLM
    from wordfreq import zipf_frequency, top_n_list
    torch.set_num_threads(args.threads)
    tok = AutoTokenizer.from_pretrained(args.model, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(args.model, local_files_only=True).eval()
    dictionary = {w.strip().lower() for w in Path('/usr/share/dict/words').read_text().splitlines()}
    # Ambiguous lexical entries and unsuitable distractors found in the first review.
    excluded = {'dont', 'cant', 'wont', 'times', 'foreskin'}
    candidates = []
    for word in top_n_list('en', 100000):
        if word in excluded or not re.fullmatch('[a-z]{2,16}', word) or word not in dictionary:
            continue
        ids = tok.encode(' '+word, add_special_tokens=False)
        freq = zipf_frequency(word, 'en')
        if len(ids) == 1 and freq >= 2.5:
            candidates.append((word, ids[0], freq))
    if not candidates: raise RuntimeError('No candidates')
    print(f'{len(candidates)} dictionary-validated single-token candidates', flush=True)
    args.outdir.mkdir(parents=True, exist_ok=True)
    audit, hashes = [], {}
    cache = {}
    for kind, filename, key in [('items','items_long.csv','item'), ('fillers','fillers.csv','filler_id')]:
        source = HERE/'out'/filename
        hashes[filename] = hashlib.sha256(source.read_bytes()).hexdigest()
        rows = read(source)
        if args.limit: rows = rows[:args.limit]
        output = []
        for number, row in enumerate(rows, 1):
            sentence = row['sentence']
            words = sentence.split()
            enc = tok(sentence, return_offsets_mapping=True, return_tensors='pt')
            offsets = enc.pop('offset_mapping')[0].tolist()
            ids = enc['input_ids'][0]
            with torch.inference_mode():
                lp = model(**enc).logits[0].log_softmax(-1) / math.log(2)
            dis = ['x-x']
            used = {w.lower().strip('.,;:!?') for w in words}
            spans = list(re.finditer(r'\S+', sentence))
            for position, span in enumerate(spans[1:], 2):
                word = span.group()
                # GPT-2 offsets may include a preceding space; use overlap with word.
                indices = [i for i,(a,b) in enumerate(offsets) if a < span.end() and b > span.start()]
                assert indices and indices[0] > 0, (word, offsets)
                real_bits = sum(-float(lp[i-1,ids[i]]) for i in indices)
                clean = word.lower().strip('.,;:!?')
                freq = zipf_frequency(clean, 'en')
                context = tuple(words[:position])
                if context in cache:
                    chosen = cache[context]
                else:
                    pool = []
                    for candidate, token_id, cf in candidates:
                        if candidate in used: continue
                        ld, fd = abs(len(candidate)-len(clean)), abs(cf-freq)
                        if ld > 2 or fd > 1.25: continue
                        bits = -float(lp[indices[0]-1, token_id])
                        passes = bits >= args.min_bits and bits-real_bits >= args.min_delta
                        # Prefer strict matching, then threshold, then matching distance.
                        rank = (not passes, ld > 1 or fd > .6, ld + fd*2, -bits)
                        pool.append((rank, candidate, bits, ld, fd))
                    if not pool: raise RuntimeError(f'No matched candidates for {word!r}')
                    _, candidate, bits, ld, fd = min(pool)
                    chosen = candidate
                    cache[context] = chosen
                c = next(c for c in candidates if c[0] == chosen)
                bits = -float(lp[indices[0]-1,c[1]])
                ld, fd = abs(len(chosen)-len(clean)), abs(c[2]-freq)
                dis.append(chosen); used.add(chosen)
                audit.append(dict(kind=kind, item=row[key], condition=row.get('condition','filler'),
                    position=position, word=word, distractor=chosen,
                    word_bits=round(real_bits,4), distractor_bits=round(bits,4),
                    delta_bits=round(bits-real_bits,4), length_delta=ld, zipf_delta=round(fd,4),
                    threshold_pass=bits>=args.min_bits and bits-real_bits>=args.min_delta,
                    match_pass=ld<=1 and fd<=.6))
            assert len(dis) == len(words)
            output.append(dict(item_id=row[key],condition=row.get('condition','filler'),sentence=sentence,distractors=' '.join(dis)))
            if number % 12 == 0: print(f'{kind}: {number}/{len(rows)}', flush=True)
        write(args.outdir/f'{kind}_generated.csv',output,['item_id','condition','sentence','distractors'])
    write(args.outdir/'generation_audit.csv',audit,list(audit[0]))
    metadata = dict(model=args.model, model_commit=getattr(model.config,'_commit_hash',None),
        transformers=transformers.__version__, torch=torch.__version__,
        min_bits=args.min_bits,min_delta=args.min_delta, source_sha256=hashes,
        candidate_count=len(candidates), smoke_test=bool(args.limit),
        method='GPT-2 single-token candidates; wordfreq 3.1.1; /usr/share/dict/words',
        review_status='UNREVIEWED: high LM surprisal does not guarantee ungrammaticality')
    (args.outdir/'generation_manifest.json').write_text(json.dumps(metadata,indent=2)+'\n')
    print(f'Wrote {args.outdir}',flush=True)

if __name__ == '__main__': main()
