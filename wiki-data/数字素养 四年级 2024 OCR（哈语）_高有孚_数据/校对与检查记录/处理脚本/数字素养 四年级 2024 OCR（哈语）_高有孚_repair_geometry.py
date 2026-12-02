from pathlib import Path
import fitz,json,io,shutil,collections
from PIL import Image
P=Path('/workspace/digital_literacy_work');by=collections.defaultdict(list)
for c in json.loads((P/'review/geometry_candidates.json').read_text()):by[c['page']].append(c)
records=[]
for n,cs in by.items():
 p=P/'rebuilt_pages'/f'{n:03}.pdf';old=P/'rebuilt_before_geometry_repair';src=old/p.name if (old/p.name).exists() else p;a=json.loads(src.with_suffix('.json').read_text());sp=a['spans'];im=Image.open(P/'original'/f'{n:03}.png');boxes=[];covered=set()
 for c in cs:
  b=c['bbox'];cy=(b[1]+b[3])/2;hh=b[3]-b[1];row=[(i,s) for i,s in enumerate(sp) if abs((s['bbox'][1]+s['bbox'][3])/2-cy)<.42*min(hh,s['bbox'][3]-s['bbox'][1])]
  bb=[max(0,int(min(s['bbox'][0] for i,s in row))-3),max(0,int(min(s['bbox'][1] for i,s in row))-3),min(im.width,int(max(s['bbox'][2] for i,s in row))+3),min(im.height,int(max(s['bbox'][3] for i,s in row))+3)]
  if bb not in boxes:boxes.append(bb)
  covered.update(i for i,s in row)
 if not (old/p.name).exists():
  old.mkdir(exist_ok=True);shutil.copy2(p,old/p.name);shutil.copy2(p.with_suffix('.json'),old/p.with_suffix('.json').name)
 d=fitz.open(src);page=d[0];xs=page.get_contents()[-len(sp):];assert len(xs)==len(sp) and all(d.xref_stream(x).count(b'BT')==1 for x in xs)
 for i in covered:d.update_stream(xs[i],b'');sp[i]['graphic']=True;sp[i]['geometry_repair']='Localized source row preserves original glyph width; corrected text remains Unicode lookup.'
 for b in boxes:
  buf=io.BytesIO();im.crop(b).save(buf,format='PNG');page.insert_image(fitz.Rect(b),stream=buf.getvalue());a['localized_graphic_regions'].append(b)
 temp=p.with_suffix('.tmp.pdf');d.save(temp,garbage=1,deflate=True);d.close();temp.replace(p);p.with_suffix('.json').write_text(json.dumps(a,ensure_ascii=False,indent=2));records.append({'page':n,'candidate_ids':[c['id'] for c in cs],'retained_local_source_boxes':boxes,'lookup_line_ids':[sp[i]['id'] for i in sorted(covered)]})
(P/'review/geometry_visual_repair.json').write_text(json.dumps({'reason':'Source inspection confirmed short corrected words/numerals should not be stretched to their previous multi-character raw boxes. Preserve these localized source rows and Unicode text independently; no source or final OCR changes.','repairs':records},ensure_ascii=False,indent=2));print('patched',len(records),'pages',sum(len(r['retained_local_source_boxes']) for r in records),'local rows')
