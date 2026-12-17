#!/usr/bin/env python3
"""Check complete exports, preserved tokens, shared prefixes, and fail-fast behavior."""
import csv, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path
HERE=Path(__file__).resolve().parent

def read(p):
    with open(p,newline='') as f: return list(csv.DictReader(f))

def main():
    items=read(HERE/'out/items_long.csv'); fillers=read(HERE/'out/fillers.csv')
    generated=read(HERE/'out/amaze/items_generated.csv')
    final=read(HERE/'out/maze/items_maze.csv')
    source={(r['item'],r['condition']):r for r in items}
    assert len(generated)==len(final)==216
    assert Counter(r['group'] for r in final)=={str(i):36 for i in range(1,7)}
    seen={}
    for r in final:
        orig=source[r['item'],r['condition']]
        assert r['sentence']==orig['sentence']
        words=r['sentence'].split(); dis=r['distractors'].split()
        assert len(words)==len(dis) and dis[0]=='x-x'
        assert words[int(r['pos_rel'])-1]==r['filler_type']
        for pos in ['pos_P','pos_name','pos_from','pos_reveal']:
            i=int(r[pos])-1
            assert dis[i]==orig['distractors'].split()[i]
        for i,d in enumerate(dis):
            key=(r['item'],tuple(words[:i+1]))
            assert key not in seen or seen[key]==d
            seen[key]=d
    gf=read(HERE/'out/maze/fillers_maze.csv')
    assert len(gf)==len(fillers)==72
    for a,b in zip(fillers,gf):
        assert a['sentence']==b['sentence']
        assert len(b['sentence'].split())==len(b['distractors'].split())
    base=[sys.executable,str(HERE/'postprocess_amaze.py'),'--items',str(HERE/'out/items_long.csv'),
          '--fillers',str(HERE/'out/fillers.csv')]
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        for name,field in [('items','sentence'),('fillers','sentence')]:
            rows=read(HERE/f'out/amaze/{name}_generated.csv')
            assert rows[0][field].endswith('.')
            rows[0][field]=rows[0][field][:-1]+' .'
            bad=tmp/f'{name}.csv'
            with bad.open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
            args=base+['--amaze_items',str(bad if name=='items' else HERE/'out/amaze/items_generated.csv'),
                       '--amaze_fillers',str(bad if name=='fillers' else HERE/'out/amaze/fillers_generated.csv'),
                       '--outdir',str(tmp/name)]
            result=subprocess.run(args,capture_output=True,text=True)
            assert result.returncode!=0 and 'mismatch' in result.stderr, result
            assert not (tmp/name/'items_maze.csv').exists()
    print('PASS: 216 items, six lists, 72 fillers; exact sentences, critical distractors, shared prefixes; split-period rejection for both inputs.')

if __name__=='__main__':main()
