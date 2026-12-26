"""Triangle opening with manually estimated narration boundaries."""
from editor import planned_rows,Path,json,render,duration
import sys
p=Path('Projects/Triangle')
plan=json.loads((p/'beats.json').read_text())
rows=planned_rows((p/'script.txt').read_text(),plan['beats'])
print(len(rows),'beats')
dest=Path('.local/demo')
dest.mkdir(exist_ok=True,parents=True)
voice=sys.argv[2] if len(sys.argv)>2 else None
if voice:
    starts=[0,7.54,11.37,19.1,30]
    rows=rows[:4]
    for r,a,b in zip(rows,starts,starts[1:]):
        r.update(start=a,end=b)
    # render() checks duration against the full track before applying --limit
    rows[-1]['end']=duration(voice)
(dest/'timeline.json').write_text(json.dumps(dict(movie=dict(duration=duration(sys.argv[1])),voice_aligned=bool(voice),shots=rows),ensure_ascii=False,indent=2))
render(dest,sys.argv[1],voice,str(dest/('selected.mp4' if voice else 'opening.mp4')),30 if voice else 60)
