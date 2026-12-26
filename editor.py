import argparse, json, re, subprocess as sp, zipfile, io, difflib
from pathlib import Path

def duration(file):
    return float(sp.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',file]))

def cues(script,voice=None):
    parts=[]
    t=0
    words=[]
    for item in re.split(r'(\[pause [\d.]+m?s\])',script):
        if item.startswith('[pause'):
            t+=float(item.split()[1].rstrip('ms]'))/(1000 if item.endswith('ms]') else 1)
        elif item.strip():
            tokens=item.split()
            n=1
            for i in range(n):
                chunk=tokens[i*len(tokens)//n:(i+1)*len(tokens)//n]
                parts.append((t,len(words),' '.join(chunk)))
                words.extend(chunk)
                t+=len(chunk)*60/145
    if not parts: raise ValueError('Empty script')
    anchors=[(0,0)]
    end=t
    if voice:
        from faster_whisper import WhisperModel
        import torch
        end=duration(voice)
        model=WhisperModel('small',device='cuda' if torch.cuda.is_available() else 'cpu',compute_type='float16' if torch.cuda.is_available() else 'int8')
        segments,_=model.transcribe(str(voice),language='hi',word_timestamps=True)
        spoken=[w for seg in segments for w in seg.words]
        clean=lambda x:x.strip(' ।,!?."“”').lower()
        matches=difflib.SequenceMatcher(None,list(map(clean,words)),[clean(w.word) for w in spoken],autojunk=False)
        for a,b,size in matches.get_matching_blocks():
            if size>=3:
                for i in range(size):
                    if a+i and anchors[-1][1]<spoken[b+i].start<end:
                        anchors.append((a+i,spoken[b+i].start))
        print('Matched word anchors',len(anchors)-1,'of',len(words))
        if len(anchors)<len(words)*.1: raise ValueError('Too few matching words. Check Hindi voice and script.')
        anchors.append((len(words),end))
    if voice: import numpy as np
    starts=np.interp([x[1] for x in parts],*zip(*anchors)) if voice else [x[0] for x in parts]
    return [dict(start=round(float(a),3),end=round(float(b),3),text=x[2]) for x,a,b in zip(parts,starts,list(starts[1:])+[end])]

def planned_rows(script,plan,voice=None):
    # Insert zero-duration boundaries at selected phrases, then merge everything
    # between successive boundaries, retaining all spoken words and pauses.
    pieces=[]
    cursor=0
    for beat in plan:
        pos=script.index(beat['phrase'],cursor)
        pieces.append(script[cursor:pos])
        cursor=pos
    pieces.append(script[cursor:])
    raw=cues('[pause 0s]'.join(pieces),voice)
    out=[]
    for r in raw:
        if len(out)<len(plan) and r['text'].startswith(plan[len(out)]['phrase']):
            out.append(dict(r,source=plan[len(out)]['source'],clip=0))
        else:
            if not out: raise ValueError('First beat must start the script')
            out[-1]['text']+=' '+r['text']
            out[-1]['end']=r['end']
    if len(out)!=len(plan): raise ValueError('Check beats.json against the narration')
    return out

def analyze(p,archive,voice):
    import numpy as np
    from PIL import Image
    from sentence_transformers import SentenceTransformer
    script=(p/'script.txt').read_text()
    if (p/'beats.json').exists():
        plan=json.loads((p/'beats.json').read_text())
        with zipfile.ZipFile(archive) as z:
            meta=json.loads(z.read('meta.json'))
        if meta['sha256']!=plan['movie']: raise ValueError('Beat timestamps require the original movie copy')
        rows=planned_rows(script,plan['beats'],voice)
        (p/'timeline.json').write_text(json.dumps(dict(movie=meta,voice_aligned=bool(voice),shots=rows),ensure_ascii=False,indent=2))
        print('Using selected story beats:',len(rows))
        return
    rows=cues(script,voice)
    with zipfile.ZipFile(archive) as z:
        meta=json.loads(z.read('meta.json'))
        if meta['project']!=p.name: raise ValueError('Wrong project archive')
        names=sorted(n for n in z.namelist() if n.endswith('.jpg'))
        cache=p/'features.npz'
        features=[]
        if cache.exists():
            with np.load(cache,allow_pickle=False) as data:
                if str(data['meta'])==json.dumps(meta): features=list(data['vectors'])
        if len(features)<len(names):
            vision=SentenceTransformer('sentence-transformers/clip-ViT-B-32')
            for i in range(len(features),len(names),64):
                imgs=[Image.open(io.BytesIO(z.read(n))).convert('RGB') for n in names[i:i+64]]
                features.extend(vision.encode(imgs,normalize_embeddings=True,batch_size=16))
                np.savez_compressed(cache,meta=json.dumps(meta),vectors=np.asarray(features,dtype='float16'))
                print(len(features),'/',len(names),flush=True)
            del vision
    text=SentenceTransformer('sentence-transformers/clip-ViT-B-32-multilingual-v1')
    scores=text.encode([r['text'] for r in rows],normalize_embeddings=True)@np.asarray(features).T
    used=set()
    for i,(r,s) in enumerate(zip(rows,scores)):
        rank=np.argsort(-s)
        choices=[int(j) for j in rank if j not in used][:5] or [int(rank[0])]
        used.add(choices[0])
        times=[round((j+.5)*meta['step'],3) for j in choices]
        r.update(source=times[0],alternatives=times[1:],clip=0)
    (p/'timeline.json').write_text(json.dumps(dict(movie=meta,voice_aligned=bool(voice),shots=rows),ensure_ascii=False,indent=2))
    print('Saved',p/'timeline.json')

def render(p,movie,voice,output,limit):
    data=json.loads((p/'timeline.json').read_text())
    if bool(voice)!=data['voice_aligned']: raise ValueError('Use the same voice setting as analysis')
    if abs(duration(movie)-data['movie']['duration'])>1: raise ValueError('Movie duration mismatch')
    rows=data['shots']
    if voice and abs(duration(voice)-rows[-1]['end'])>.2: raise ValueError('Voice duration mismatch')
    fps=24
    vf='scale=1280:720:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1'
    raw=['-f','rawvideo','-pix_fmt','yuv420p']
    cmd=['ffmpeg','-v','error','-n',*raw,'-s','1280x720','-r','24','-i','pipe:0']
    if voice: cmd+=['-i',voice,'-map','0:v','-map','1:a:0','-map_chapters','-1','-c:a','aac','-shortest']
    enc=sp.Popen(cmd+['-c:v','libx264','-preset','veryfast','-crf','18','-movflags','+faststart',output],stdin=sp.PIPE)
    try:
        for row in rows:
            count=round(min(limit,row['end'])*fps)-round(row['start']*fps)
            if row['start']>=limit: break
            if count<=0: continue
            frames=min(count,max(1,round(min(3,row['clip'])*fps)))
            buf=sp.check_output(['ffmpeg','-v','error','-ss',str(row['source']),'-i',movie,'-an','-vf',vf+',fps=24','-frames:v',str(frames),*raw,'pipe:1'])
            size=1280*720*3//2
            if len(buf)<size: raise ValueError(row)
            enc.stdin.write(buf)
            for _ in range(count-len(buf)//size): enc.stdin.write(buf[-size:])
    finally:
        enc.stdin.close()
        if enc.wait(): raise RuntimeError('Export failed. Choose a new output filename.')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=['analyze','render'])
    parser.add_argument('input')
    parser.add_argument('--project',default='Triangle')
    parser.add_argument('--voice')
    parser.add_argument('--output',default='preview.mp4')
    parser.add_argument('--limit',type=float,default=float('inf'))
    a=parser.parse_args()
    p=Path('Projects')/a.project
    if a.mode=='analyze': analyze(p,a.input,a.voice)
    else: render(p,a.input,a.voice,a.output,a.limit)
