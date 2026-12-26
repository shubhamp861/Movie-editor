import unittest, tempfile, json, subprocess as sp
from pathlib import Path
from editor import cues,render,duration

class TestEditor(unittest.TestCase):
    def test_timing(self):
        shots=cues('एक दो [pause 500ms] तीन')
        self.assertAlmostEqual(shots[1]['start'],120/145+.5,places=3)
        self.assertEqual(shots[0]['end'],shots[1]['start'])
    def test_video(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            m=str(p/'input.mp4')
            v=str(p/'voice.wav')
            out=str(p/'out.mp4')
            sp.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=320x180:duration=2',m],check=True)
            sp.run(['ffmpeg','-v','error','-f','lavfi','-i','anullsrc','-t','1',v],check=True)
            rows=[dict(start=0,end=.5,source=0,clip=0),dict(start=.5,end=1,source=1,clip=.5)]
            (p/'timeline.json').write_text(json.dumps(dict(movie=dict(duration=2),voice_aligned=True,shots=rows)))
            render(p,m,v,out,1)
            self.assertAlmostEqual(duration(out),1,places=1)
if __name__=='__main__': unittest.main()
