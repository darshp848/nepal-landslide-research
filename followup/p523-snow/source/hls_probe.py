from pathlib import Path
import json,sys,io
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[2]/'code/nisar'))
import remote,tifffile
urls=json.loads((D/'hls_sources.json').read_text())
def probe():
 f=next(v['Fmask'] for k,v in urls.items() if '.2026224' in k) if any('.2026224' in k for k in urls) else next(iter(urls.values()))['Fmask']
 try:
  r=remote.RangeFile(f,block=16384,threads=1)
  with tifffile.TiffFile(io.BytesIO(r.read(16384))) as t:
   g=t.pages[0];print('valid',g.shape,g.tilelength,g.tilewidth,g.tags['ModelPixelScaleTag'].value,min(g.dataoffsets),g.dtype,g.compression.name,r.size)
 except Exception as e:print(type(e).__name__,str(e)[:8] if str(e).startswith('HTTP ') else 'unverified')
if __name__=='__main__':probe()


