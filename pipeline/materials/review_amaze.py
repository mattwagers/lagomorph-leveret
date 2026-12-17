#!/usr/bin/env python3
"""Build an explicit human review queue from the effective, postprocessed alternatives."""
import csv,json
from postprocess_amaze import SUSPECT
from pathlib import Path
HERE=Path(__file__).resolve().parent

def read(p):
    with p.open(newline='') as f:return list(csv.DictReader(f))

def main():
    out=HERE/'out'
    audit={(r['kind'],r['item'],r['condition'],int(r['position'])):r for r in read(out/'amaze/generation_audit.csv')}
    queue=[]
    flags=[]
    for kind,file in [('items','items_maze.csv'),('fillers','fillers_maze.csv')]:
        for r in read(out/'maze'/file):
            words=r['sentence'].split(); dis=r['distractors'].split()
            item=r.get('item',r.get('filler_id'));cond=r.get('condition','filler')
            crit=[int(r[k]) for k in ('pos_P','pos_name','pos_from','pos_reveal')] if kind=='items' else []
            for i,(w,d) in enumerate(zip(words,dis),1):
                if i==1:continue
                hand=i in crit
                if kind == 'items':
                    lw={x.lower().strip('.,') for x in words}
                    reason=[]
                    if d.lower() in lw: reason.append('distractor is a word elsewhere in sentence')
                    if any(abs(i-p)<=1 for p in crit) and d.lower() in SUSPECT:
                        reason.append('function-word distractor near critical region')
                    if str(i)==r.get('pos_rel') and (d.lower() in SUSPECT or d.lower().endswith(('ed','s'))):
                        reason.append('relativizer-position distractor may continue the NP (verb/prep?)')
                    flags.extend(dict(item=item,condition=cond,flag=x,word=w,distractor=d) for x in reason)
                a=audit[kind,item,cond,i]
                repaired = not hand and d != a['distractor']
                queue.append(dict(kind=kind,item=item,condition=cond,position=i,
                    region='critical' if hand else ('relativizer' if str(i)==r.get('pos_rel') else ('critical_neighbor' if any(abs(i-p)<=1 for p in crit) else 'other')),
                    prefix=' '.join(words[:i-1]),word=w,distractor=d,source='hand_set' if hand else ('pass3_repair' if repaired else 'GPT-2'),
                    threshold_pass='hand_set' if hand else ('not_rescored' if repaired else a['threshold_pass']),match_pass='hand_set' if hand else ('not_rescored' if repaired else a['match_pass']),
                    decision='',replacement='',review_notes=''))
    with (out/'maze/review_queue.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=queue[0]);w.writeheader();w.writerows(queue)
    with (out/'maze/review_flags.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['item','condition','flag','word','distractor']);w.writeheader();w.writerows(flags)
    summary=dict(status='PENDING_HUMAN_REVIEW',choices=len(queue),
        generated_threshold_fallbacks=sum(r['threshold_pass']=='False' for r in queue),
        generated_matching_fallbacks=sum(r['match_pass']=='False' for r in queue),
        slot_repaired_choices=sum(r['source']=='pass3_repair' for r in queue),
        residual_review_entries=len(read(out/'maze/residual_generated_for_review.csv')) if (out/'maze/residual_generated_for_review.csv').exists() else None,
        heuristic_flags=len(read(out/'maze/review_flags.csv')))
    (out/'maze/review_status.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary))

if __name__=='__main__':main()
