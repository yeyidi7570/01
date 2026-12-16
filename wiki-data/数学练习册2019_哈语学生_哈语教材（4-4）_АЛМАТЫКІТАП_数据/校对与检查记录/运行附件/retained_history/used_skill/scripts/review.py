"""Conservative review glue; humans/Agents must supply source-based decisions.

Adapted from math2026p1_work/{compare_reviews,assemble_final}.py, with explicit
decisions instead of historical default-B picks. No automatic visual judgment.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
from PIL import Image
from ocr import read, put, scope, profile, bbox_ok, validate_page, sha


def inputs(work):
    result = []
    for n in scope(work):
        raw = read(work / 'raw' / f'{n:03}.json')
        a = read(work / 'round1' / f'{n:03}.json')
        b = read(work / 'round2' / f'{n:03}.json')
        ids = validate_page(raw, n, raw['width'], raw['height'])
        for r in [a, b]:
            if r['page'] != n or not set(r['corrections']) <= ids:
                raise ValueError(f'Review page/ID mismatch: {n}')
            if not all(isinstance(t, str) for t in r['corrections'].values()):
                raise ValueError('Corrections must contain literal text strings')
            for group in ['additions', 'math_regions']:
                for z in r.get(group, []):
                    if not bbox_ok(z['bbox'], raw['width'], raw['height']):
                        raise ValueError(f'Review bbox outside image: {n}')
        result.append((n, raw, a, b))
    return result


def fingerprint(work):
    fs = [work / 'source_profile.json', work / 'pages_profile.json']
    fs += [work / k / f'{n:03}.json' for n in scope(work) for k in ['raw', 'round1', 'round2']]
    fs += [work / 'original' / f'{n:03}.png' for n in scope(work)]
    return hashlib.sha256(json.dumps([(p.relative_to(work).as_posix(), sha(p)) for p in fs]).encode()).hexdigest()


def differences(work):
    out = []
    for n, raw, a, b in inputs(work):
        for line in raw['lines']:
            aa = a['corrections'].get(line['id'], line['text'])
            bb = b['corrections'].get(line['id'], line['text'])
            if aa != bb:
                out.append(dict(key=f'L{n:03}:{line["id"]}', page=n, kind='line',
                                bbox=line['bbox'], raw=line['text'], a=aa, b=bb))
        # No guessed geometric pairing. Main reviewer explicitly resolves the entire
        # proposed region list, including coincident/contained/one-round-only items.
        for field in ['additions', 'math_regions']:
            if a.get(field, []) or b.get(field, []):
                out.append(dict(key=f'R{n:03}:{field}', page=n, kind=field,
                                a=a.get(field, []), b=b.get(field, [])))
    return out


def compare(a):
    work, out = Path(a.work).resolve(), Path(a.output).resolve()
    if out.exists():
        raise FileExistsError('Choose a new review directory; retained decisions are immutable')
    items = differences(work)
    put(out / 'differences.json', dict(input_fingerprint=fingerprint(work), items=items))
    for d in items:
        if 'bbox' in d:
            im = Image.open(work / 'original' / f'{d["page"]:03}.png')
            x0, y0, x1, y1 = d['bbox']
            im.crop((max(0, int(x0)-15), max(0, int(y0)-15),
                     min(im.width, int(x1)+15), min(im.height, int(y1)+15))).save(
                         out / (d['key'].replace(':', '_') + '.png'))
    # Not an approved review; pending records are intentionally not assemblable.
    put(out / 'decisions.template.json', dict(input_fingerprint=fingerprint(work),
        reviewer_type='AI', reviewer='REQUIRED', visual_review_pages=[],
        decisions={d['key']: None for d in items}, extra_line_corrections={},
        unresolved_by_page={}, notes=[],
        instructions='Compare full original scans, then crops. Each line: {text,reason}; '
        'each region group: {regions:[{bbox,text,reason,source_line_ids?}],reason}. '
        'math_regions text is literal transcription, not inferred answers. '
        'Use empty regions to reject all proposals. Never fabricate approval.'))
    print(f'{len(items)} adjudication objects; all line differences and region lists require explicit decisions: {out}')


def overlap(a, b):
    return max(0, min(a[2],b[2])-max(a[0],b[0])) * max(0,min(a[3],b[3])-max(a[1],b[1]))


def assemble(a):
    work = Path(a.work).resolve()
    dest = Path(a.output).resolve()
    if dest.exists() and any(dest.iterdir()):
        raise FileExistsError('Candidate final directory must be new/empty; never replace retained final')
    decisions = read(a.decisions)
    if decisions.get('input_fingerprint') != fingerprint(work):
        raise ValueError('Decision evidence changed or missing fingerprint')
    if decisions.get('reviewer_type') not in ['AI', 'human'] or decisions.get('reviewer') in [None, '', 'REQUIRED']:
        raise ValueError('Record actual reviewer type/identity')
    if sorted(decisions.get('visual_review_pages', [])) != scope(work):
        raise ValueError('Main reviewer must directly inspect every selected scan; no automatic attestation')
    diffs = differences(work)
    required = {d['key'] for d in diffs}
    if not required <= set(decisions['decisions']) or any(not decisions['decisions'][k] for k in required):
        raise ValueError('Every disagreement/region list needs an explicit source-based decision')
    allowed_lines = {f'L{n:03}:{l["id"]}' for n,raw,_,_ in inputs(work) for l in raw['lines']}
    if not set(decisions.get('extra_line_corrections', {})) <= allowed_lines:
        raise ValueError('Unknown extra correction line ID')
    finals = []
    for n, raw, ra, rb in inputs(work):
        out = copy.deepcopy(raw)
        out['lines'] = []
        for l in raw['lines']:
            key = f'L{n:03}:{l["id"]}'
            aa, bb = [r['corrections'].get(l['id'], l['text']) for r in [ra, rb]]
            d = decisions.get('extra_line_corrections', {}).get(key) or decisions['decisions'].get(key)
            if d and (not isinstance(d.get('text'), str) or not d.get('reason')):
                raise ValueError(f'Literal text and reason required: {key}')
            z = dict(l, raw_text=l['text'], text=d['text'] if d else aa,
                     review_decision=d['reason'] if d else 'two_AI_rounds_agree_not_human_confirmation')
            if d and 'bbox' in d:
                if not bbox_ok(d['bbox'],raw['width'],raw['height']):
                    raise ValueError(f'Invalid reviewed geometry: {key}')
                z['raw_bbox']=l['bbox'];z['bbox']=d['bbox']
                z['poly']=[[d['bbox'][0],d['bbox'][1]],[d['bbox'][2],d['bbox'][1]],
                           [d['bbox'][2],d['bbox'][3]],[d['bbox'][0],d['bbox'][3]]]
            out['lines'].append(z)
        rawids = {l['id'] for l in raw['lines']}
        out['math_regions'] = []
        for field, prefix in [('math_regions','math'), ('additions','add')]:
            d = decisions['decisions'].get(f'R{n:03}:{field}')
            if d is None:
                continue
            if not isinstance(d.get('regions'), list) or not d.get('reason'):
                raise ValueError(f'Explicit region array/reason required: {n}:{field}')
            for i, region in enumerate(d['regions'], 1):
                box, text = region['bbox'], region['text']
                if not bbox_ok(box,raw['width'],raw['height']) or not isinstance(text,str) or not region.get('reason'):
                    raise ValueError('Invalid adjudicated region; inspect source, do not clip/guess')
                ids = region.get('source_line_ids', [])
                if not set(ids) <= rawids:
                    raise ValueError('Region source_line_ids must refer to retained raw IDs')
                if field == 'math_regions':
                    covered = [l for l in out['lines'] if overlap(l['bbox'],box) > .55 *
                               (l['bbox'][2]-l['bbox'][0])*(l['bbox'][3]-l['bbox'][1])]
                    # Main reviewer supplies explicit IDs; no silent fragment deletion.
                    if any(l['id'] not in ids and l['text'] for l in covered):
                        raise ValueError('Math replacement overlaps active unlisted OCR lines; adjudicate explicitly')
                    for l in out['lines']:
                        if l['id'] in ids:
                            l['suppressed_region_text']=l['text'];l['text']=''
                            l['review_decision']='explicit_source_reviewed_math_replacement'
                    out['math_regions'].append(dict(bbox=box,transcription=text,reason=region['reason']))
                out['lines'].append(dict(id=f'{prefix}_{i}',text=text,bbox=box,
                    source_line_ids=ids,source_graphic=True,origin='main_source_reviewed_region',
                    poly=[[box[0],box[1]],[box[2],box[1]],[box[2],box[3]],[box[0],box[3]]]))
        issues=[]
        for r in [ra,rb]:
            u=r.get('uncertainties',r.get('notes',[]))
            issues += [u] if isinstance(u,str) else u
        issues += decisions.get('unresolved_by_page',{}).get(str(n),[])
        out['uncertainties']=issues
        out['review']=dict(rounds=2,reviewer_type=decisions['reviewer_type'],
            main_reviewer=decisions['reviewer'],main_adjudication='source_scan_comparison',
            source_preserved=True,human_confirmation_status=(
                'recorded_by_named_human' if decisions['reviewer_type']=='human' else 'not_recorded'),
            input_fingerprint=decisions['input_fingerprint'])
        validate_page(out,n,raw['width'],raw['height'])
        finals.append(out)
    # All candidates validated before any final file is written. New directory only.
    for out in finals:
        put(dest / f'{out["page"]:03}.json',out)
    put(dest.parent / (dest.name+'_adjudication.json'),decisions)
    print(f'{len(finals)} candidate final pages written to NEW directory {dest}; unresolved items retained')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    s=sub.add_parser('compare');s.add_argument('--work',required=True);s.add_argument('--output',required=True);s.set_defaults(fn=compare)
    s=sub.add_parser('assemble')
    for k in ['work','decisions','output']:s.add_argument('--'+k,required=True)
    s.set_defaults(fn=assemble)
    a=p.parse_args();a.fn(a)
