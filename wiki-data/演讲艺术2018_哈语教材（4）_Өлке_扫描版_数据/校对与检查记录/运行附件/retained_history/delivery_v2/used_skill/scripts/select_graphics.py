"""Merge source-viewed first-round graphic records; no semantic auto-selection."""
import argparse,json
from pathlib import Path
from PIL import Image
from delivery_common import *
def main(a):
 w=Path(a.work);ns=set(scoped(w));graphics={};circles={}
 def walk(o,n=None,circle=False):
  if isinstance(o,list):
   for v in o:walk(v,n,circle)
  elif isinstance(o,dict):
   n=o.get('page',n)
   if n is not None:
    require(n in ns,'Graphic evidence outside work scope');ww,hh=Image.open(w/'original'/f'{n:03}.png').size
    if not circle and 'bbox' in o:
     b=o['bbox'];require(len(b)==4 and 0<=b[0]<b[2]<=ww and 0<=b[1]<b[3]<=hh,'Graphic bbox outside this original');graphics.setdefault(str(n),[]).append(b)
    if circle and 'center' in o and 'radius' in o:
     x,y=o['center'];r=o['radius'];require(r>0 and r<x<ww-r and r<y<hh-r,'Invalid empty circle');circles.setdefault(str(n),[]).append([x,y,r])
   for k,v in o.items():
    if k not in ['bbox','center'] and isinstance(v,(dict,list)):walk(v,n,circle)
 for f in sorted((w/'review').glob('graphics_a*.json')):walk(read(f))
 for f in sorted((w/'review').glob('empty_circles_a*.json')):walk(read(f),circle=True)
 put(a.graphics_output,graphics);put(a.circles_output,circles);print('Recorded source-viewed graphic regions:',sum(map(len,graphics.values())),'empty circles:',sum(map(len,circles.values())))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',required=True);p.add_argument('--graphics-output',required=True);p.add_argument('--circles-output',required=True);main(p.parse_args())
