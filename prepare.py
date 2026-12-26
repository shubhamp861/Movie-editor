"""Run locally. Only the compressed samples go to Colab."""
import sys, subprocess as sp, pathlib, zipfile, json, hashlib

def main(movie, project='Triangle', step='5'):
    step=int(step)
    if step<1: raise ValueError('Use whole seconds >= 1')
    path=pathlib.Path('.local')/project
    path.mkdir(parents=True, exist_ok=True)
    duration=float(sp.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',movie]))
    with open(movie,'rb') as f:
        digest=hashlib.sha256()
        for block in iter(lambda:f.read(1048576),b''): digest.update(block)
    with zipfile.ZipFile(path/'frames.zip','w') as z:
        z.writestr('meta.json',json.dumps(dict(project=project,step=step,duration=duration,sha256=digest.hexdigest())))
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            sp.run(['ffmpeg','-v','error','-i',movie,'-an','-vf',f'fps=1/{step}:round=near,scale=384:-2','-q:v','4',d+'/%06d.jpg'],check=True)
            for f in sorted(pathlib.Path(d).glob('*.jpg')):
                z.write(f,f.name)
    print(path/'frames.zip')
if __name__=='__main__': main(*sys.argv[1:])
