"""Parameterization of the executed raw-ID/region geometry check. No text writes."""
import argparse
from pathlib import Path
from delivery_common import *
def main(a):
 w=Path(a.work);final=Path(a.final_dir);final=final if final.is_absolute() else w/final;bad=[];count=0
 for n in scoped(w):
  raw={x['id']:x for x in read(w/'raw'/f'{n:03}.json')['lines']}
  for x in read(final/f'{n:03}.json')['lines']:
   for i in x.get('source_line_ids',[]):
    require(i in raw,'Unknown raw source ID');b=raw[i]['bbox'];c=x['bbox'];ratio=max(0,min(c[2],b[2])-max(c[0],b[0]))*max(0,min(c[3],b[3])-max(c[1],b[1]))/((b[2]-b[0])*(b[3]-b[1]));count+=1
    if ratio<.5:bad.append({'page':n,'region':x['id'],'source_id':i,'source_bbox':b,'region_bbox':c,'overlap_ratio':ratio})
 put(a.output,{'source_id_associations':count,'low_overlap_associations':bad,'note':'Candidates only: parent must inspect source and repair selection in a new revision, never silently remove adjacent text.'});print('Associations:',count,'low-overlap candidates:',len(bad))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--work',required=True);p.add_argument('--final-dir',default='final');p.add_argument('--output',required=True);main(p.parse_args())
