"""Safe orchestration around the project's retained page/bundle formats.

New glue: explicit scope, immutable reuse, isolated page timeout/retry, checks and
export. Recognition settings/data shapes are retained from the historical scripts.
This program never performs visual proofreading, semantic segmentation or Git writes.
"""
import argparse
import collections
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

TAGS = {'raw': '原始OCR', 'final': '最终校对', 'round1': '第一轮校对',
        'round2': '第二轮校对', 'layout': '版面分析'}
HERE = Path(__file__).resolve().parent


def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8'),
                      parse_constant=lambda s: (_ for _ in ()).throw(ValueError(s)))


def sha(p):
    with Path(p).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def put(p, obj):
    """Idempotent identical write; conflicting content always requires a new revision."""
    p = Path(p)
    text = json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    if p.exists():
        if p.read_text() != text:
            raise FileExistsError(f'Conflicting retained file: {p}; use a new output directory')
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + '.partial')
    tmp.write_text(text, encoding='utf-8')
    import os
    os.link(tmp, p)
    tmp.unlink()


def copy(src, dst):
    dst = Path(dst)
    if dst.exists():
        if sha(src) != sha(dst):
            raise FileExistsError(f'Reuse conflict: {dst}')
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def pages(spec, total):
    if spec == 'all':
        return list(range(1, total + 1))
    out = set()
    for token in spec.split(','):
        ends = token.strip().split('-')
        if len(ends) == 1:
            out.add(int(ends[0]))
        elif len(ends) == 2 and int(ends[0]) <= int(ends[1]):
            out.update(range(int(ends[0]), int(ends[1]) + 1))
        else:
            raise ValueError(f'Invalid page range: {token}')
    if not out or min(out) < 1 or max(out) > total:
        raise ValueError('PDF one-based pages are outside the actual source document')
    return sorted(out)


def profile(work):
    return read(Path(work) / 'source_profile.json')


def scope(work, spec=None):
    q = profile(work)
    allowed = q['processed_pdf_pages']
    chosen = pages(spec, q['pages']) if spec else allowed
    if not set(chosen) <= set(allowed):
        raise ValueError('Requested pages are not in this work revision')
    return chosen


def source_info(pdf):
    import fitz
    p = Path(pdf).resolve()
    with p.open('rb') as stream:
        header = stream.read(5)
    if header != b'%PDF-':
        raise ValueError('Not PDF bytes (possibly Drive login HTML or a Git LFS pointer)')
    with fitz.open(p) as doc:
        if doc.needs_pass:
            raise ValueError('Encrypted PDF requires an authorized accessible source')
        pp = [dict(pdf_page_number=i + 1, width_pt=x.rect.width, height_pt=x.rect.height,
                   rotation=x.rotation, has_native_text=bool(x.get_text().strip()))
              for i, x in enumerate(doc)]
    return dict(source_pdf_path=str(p), source_filename=p.name, sha256=sha(p),
                bytes=p.stat().st_size, pages=len(pp),
                pages_with_text=sum(x['has_native_text'] for x in pp),
                page_sizes=dict(collections.Counter(f"{x['width_pt']:.3f}x{x['height_pt']:.3f}" for x in pp))), pp


def inspect(a):
    info, pp = source_info(a.pdf)
    print(json.dumps(dict(**info, page_geometry=pp), ensure_ascii=False, indent=2))


def prepare(a):
    import fitz
    info, pp = source_info(a.pdf)
    selected = pages(a.pages, info['pages'])
    work = Path(a.output).resolve()
    if Path(a.book).name != a.book or a.book.endswith('.pdf'):
        raise ValueError('--book must be the complete basename without .pdf or path separators')
    if a.size:
        width, height = map(int, a.size.lower().split('x'))
        if min(width, height) < 1:
            raise ValueError('Invalid size')
        render = dict(mode='fixed_pixels', width=width, height=height)
    else:
        render = dict(mode='pdf_scale', scale=a.scale)
    info.update(book=a.book, book_id=a.book_id, language=a.language,
                processed_pdf_pages=selected, rendering=render, source_uri=a.source_uri,
                review_status='unreviewed', human_confirmation_status='not_recorded')
    # Profile guards source identity, render parameters and scope BEFORE writing images.
    put(work / 'source_profile.json', info)
    for s in ['original', *TAGS, 'review']:
        (work / s).mkdir(exist_ok=True)
    rows = []
    with fitz.open(a.pdf) as doc:
        for n in selected:
            page = doc[n - 1]
            image = work / 'original' / f'{n:03}.png'
            sx, sy = ((width / page.rect.width, height / page.rect.height)
                      if a.size else (a.scale, a.scale))
            if not image.exists():
                tmp = image.with_name(image.stem + '.partial.png')
                page.get_pixmap(matrix=fitz.Matrix(sx, sy), alpha=False).save(tmp)
                if a.size:
                    from PIL import Image
                    im = Image.open(tmp)
                    if im.size != (width, height):
                        im.resize((width, height), Image.Resampling.LANCZOS).save(tmp)
                tmp.replace(image)
            from PIL import Image
            w, h = Image.open(image).size
            expected = (width, height) if a.size else (math.ceil(page.rect.width * sx), math.ceil(page.rect.height * sy))
            if (w, h) != expected:
                raise ValueError(f'Existing image dimensions conflict: {n}: {(w,h)} != {expected}')
            rows.append(dict(**pp[n - 1], image_width=w, image_height=h,
                             source_image_sha256=sha(image), source_pdf_sha256=info['sha256']))
            if a.retain_native:
                native = page.get_text('dict')
                native['blocks'] = [b for b in native['blocks'] if 'lines' in b]
                put(work / 'original' / f'{n:03}_existing.json', native)
    put(work / 'pages_profile.json', rows)
    put(work / 'review' / 'process.json', dict(stage='prepared', source_pdf_sha256=info['sha256'],
        processed_pdf_pages=selected, rendering=render, blank_pages_not_removed=True,
        automatic_rotation_crop_or_spread_split=False,
        dependencies={p: version(p) for p in ['PyMuPDF', 'Pillow']},
        human_confirmation_status='not_recorded'))
    print(f'Prepared/reused {len(rows)} full-page images; PDF total {info["pages"]}')


def dataset_files(dataset):
    dataset = Path(dataset).resolve()
    fs = list(dataset.glob('*_最终校对.json'))
    if len(fs) != 1:
        raise ValueError('Expected one actual *_最终校对.json, not a guessed path')
    book = fs[0].name.removesuffix('_最终校对.json')
    return dataset, book, {k: dataset / f'{book}_{v}.json' for k, v in TAGS.items()}


def replay(a):
    """Read an existing delivery, copy selected page artifacts unchanged, no inference."""
    from PIL import Image
    dataset, book, files = dataset_files(a.dataset)
    wp = dataset / f'{book}_Wiki.json'
    if not wp.exists():
        raise ValueError('Replay needs the existing Wiki index for exact image/PDF/ID paths')
    wiki = read(wp)
    pdf = (dataset / wiki['source_pdf']['path']).resolve()
    info, geo = source_info(pdf)
    if info['sha256'] != wiki['source_pdf']['sha256']:
        raise ValueError('Source PDF checksum mismatch')
    selected = pages(a.pages, len(geo))
    by_page = {p['pdf_page_number']: p for p in wiki['pages']}
    if not set(selected) <= set(by_page):
        raise ValueError('Requested page absent from existing Wiki; cannot silently renumber')
    work = Path(a.output).resolve()
    info.update(book=book, book_id=wiki['book_id'], language=wiki['language'],
                processed_pdf_pages=selected, rendering=dict(mode='reused_unchanged'),
                reused_dataset=str(dataset), human_confirmation_status='not_reestablished_by_replay')
    put(work / 'source_profile.json', info)
    rows = []
    for n in selected:
        p = by_page[n]
        src = (dataset / p['image']).resolve()
        if Image.open(src).size != (p['image_width'], p['image_height']):
            raise ValueError(f'Image/Wiki dimensions disagree at PDF {n}')
        copy(src, work / 'original' / f'{n:03}.png')
        rows.append(dict(**geo[n - 1], image_width=p['image_width'], image_height=p['image_height'],
                         source_image_sha256=sha(src), source_pdf_sha256=info['sha256'],
                         printed_page_label=p.get('printed_page_label')))
    put(work / 'pages_profile.json', rows)
    for k, f in files.items():
        bundle = read(f)
        if k == 'layout' and len(bundle['pages']) != len(by_page):
            raise ValueError('Cannot infer legacy layout page mapping: bundle/Wiki count differs')
        lookup = {p['page']: p for p in bundle['pages']} if k != 'layout' else dict(zip(sorted(by_page), bundle['pages']))
        for n in selected:
            src = dataset / '逐页数据' / TAGS[k] / f'{book}_页{n:03}_{TAGS[k]}.json'
            dst = work / k / f'{n:03}.json'
            if src.exists():
                if read(src) != lookup[n]:
                    raise ValueError(f'Per-page and bundle disagree: {src}')
                copy(src, dst)
            else:
                put(dst, lookup[n])
    preserved = dict(wiki, pages=[by_page[n] for n in selected])
    put(work / 'review' / 'reused_wiki.json', preserved)
    # Preserve original adjudication/run records as historical evidence, not new approval.
    history = dataset / '校对与检查记录'
    if history.exists():
        for f in sorted(history.rglob('*')):
            if f.is_file():
                copy(f, work / 'review' / 'retained_history' / f.relative_to(history))
    put(work / 'review' / 'process.json', dict(stage='replayed_retained_data',
        source_dataset=str(dataset), source_pdf_sha256=info['sha256'], processed_pdf_pages=selected,
        inference_executed=False, proofreading_executed=False,
        text_authority='retained per-page final; no new human approval asserted'))
    print(f'Replayed {len(selected)} pages; no OCR or proofreading rerun')


def bbox_ok(b, w, h):
    return (isinstance(b, list) and len(b) == 4 and
            all(isinstance(v, (int, float)) and math.isfinite(v) for v in b) and
            0 <= b[0] < b[2] <= w and 0 <= b[1] < b[3] <= h)


def validate_page(data, n, w, h):
    import jsonschema
    jsonschema.validate(data, {'type': 'object', 'required': ['page', 'width', 'height', 'lines'],
        'properties': {'page': {'const': n}, 'width': {'const': w}, 'height': {'const': h},
                       'lines': {'type': 'array', 'items': {'type': 'object',
                        'required': ['id', 'text', 'bbox'], 'properties': {
                            'id': {'type': 'string'}, 'text': {'type': 'string'}}}}}})
    seen = set()
    for l in data['lines']:
        if l['id'] in seen or not bbox_ok(l['bbox'], w, h):
            raise ValueError(f'Invalid/duplicate line ID or out-of-bounds box: {n}:{l["id"]}')
        seen.add(l['id'])
        if 'score' in l and not (isinstance(l['score'], (int, float)) and 0 <= l['score'] <= 1):
            raise ValueError('Invalid OCR confidence')
        if 'poly' in l and l['poly'] is not None:
            if not all(len(pt) == 2 and 0 <= pt[0] <= w and 0 <= pt[1] <= h for pt in l['poly']):
                raise ValueError(f'Invalid polygon: {n}:{l["id"]}')
    return seen


def infer(a):
    from PIL import Image
    q = profile(a.work)
    selected = scope(a.work, a.pages)
    work = Path(a.work).resolve()
    records = {p['pdf_page_number']: p for p in read(work / 'pages_profile.json')}
    from environment import collect
    runtime = collect(a.python, a.cache)
    tasks = [(n, k) for n in selected for k in (['raw', 'layout'] if a.kind == 'both' else [a.kind])]

    def task(nk):
        n, k = nk
        image = work / 'original' / f'{n:03}.png'
        w, h = Image.open(image).size
        if sha(image) != records[n]['source_image_sha256']:
            raise ValueError('Source image changed; create a new revision')
        dst = work / k / f'{n:03}.json'
        if dst.exists():
            obj = read(dst)
            if k == 'raw':
                validate_page(obj, n, w, h)
            else:
                validate_layout(obj, w, h)
            return dict(page=n, kind=k, status='reused_valid', attempts=0)
        dst.parent.mkdir(exist_ok=True)
        attempts = []
        for attempt in range(a.retries + 1):
            tmp = dst.with_name(dst.name + f'.attempt{attempt}_{time.time_ns()}.partial')
            log = work / 'review' / f'{n:03}_{k}_attempt{attempt}_{time.time_ns()}.log'
            cmd = [a.python, str(HERE / 'ocr_worker.py'), '--image', str(image), '--page', str(n),
                   '--output', str(tmp), '--kind', k, '--cache', a.cache,
                   '--language', q['language'], '--det-limit', str(a.det_limit)]
            start = time.monotonic()
            try:
                with log.open('w') as out:
                    subprocess.run(cmd, stdout=out, stderr=subprocess.STDOUT, timeout=a.timeout, check=True)
                obj = read(tmp)
                validate_page(obj, n, w, h) if k == 'raw' else validate_layout(obj, w, h)
                if dst.exists():
                    raise FileExistsError(f'Concurrent output collision: {dst}')
                import os
                os.link(tmp, dst)
                tmp.unlink()
                attempts.append(dict(attempt=attempt, seconds=round(time.monotonic() - start, 3), status='ok', log=str(log)))
                return dict(page=n, kind=k, status='recognized_unreviewed', attempts=attempts)
            except (subprocess.SubprocessError, ValueError, OSError) as e:
                attempts.append(dict(attempt=attempt, status='failed', error=str(e), log=str(log)))
        return dict(page=n, kind=k, status='failed', attempts=attempts)

    with ThreadPoolExecutor(max_workers=a.workers) as pool:
        results = list(pool.map(task, tasks))
    record = dict(stage='inference', processed_pdf_pages=selected, det_limit=a.det_limit,
                  worker_python=a.python, cache=a.cache, runtime=runtime, timeout_seconds=a.timeout,
                  retries=a.retries, page_results=results)
    target = work / 'review' / f'inference_{time.time_ns()}.json'
    put(target, record)
    print(json.dumps(record, ensure_ascii=False, indent=2))
    if any(x['status'] == 'failed' for x in results):
        raise RuntimeError('Some pages failed; rerun only those page numbers in this same revision')


def validate_layout(obj, w, h):
    data = obj.get('res', obj)
    if not isinstance(data, dict) or not isinstance(data.get('boxes'), list):
        raise ValueError('Missing model layout boxes array')
    for b in data['boxes']:
        if not bbox_ok(b['coordinate'], w, h):
            raise ValueError('Out-of-bounds layout region; do not silently clip evidence')


def check(a):
    from PIL import Image
    work = Path(a.work).resolve()
    q = profile(work)
    info, _ = source_info(q['source_pdf_path'])
    if info['sha256'] != q['sha256'] or info['pages'] != q['pages']:
        raise ValueError('Original PDF identity/page count changed')
    selected = scope(work)
    profiles = read(work / 'pages_profile.json')
    image_names = {f.name for f in (work / 'original').glob('*.png')}
    expected_names = {f'{n:03}.png' for n in selected}
    if image_names != expected_names:
        raise ValueError('Full source PNG count/names disagree with the selected PDF scope')
    if [x['pdf_page_number'] for x in profiles] != selected:
        raise ValueError('Page metadata missing, duplicated or out of order')
    warnings = []
    duplicates = collections.defaultdict(list)
    findings = []
    for p in profiles:
        n = p['pdf_page_number']
        image = work / 'original' / f'{n:03}.png'
        w, h = Image.open(image).size
        if (w, h) != (p['image_width'], p['image_height']) or sha(image) != p['source_image_sha256']:
            raise ValueError(f'Image mapping/checksum conflict: PDF {n}')
        duplicates[sha(image)].append(n)
        raw = read(work / 'raw' / f'{n:03}.json')
        ids = validate_page(raw, n, w, h)
        validate_layout(read(work / 'layout' / f'{n:03}.json'), w, h)
        if not raw['lines']:
            warnings.append(dict(page=n, issue='no_ocr_lines; visually distinguish blank/artwork from missed text'))
        if a.require_final:
            final = read(work / 'final' / f'{n:03}.json')
            final_ids = validate_page(final, n, w, h)
            final_issues = final.get('uncertainties', [])
            if isinstance(final_issues, str):
                final_issues = [final_issues]
            findings.extend(dict(page=n, stage='final', issue=x) for x in final_issues)
            if not ids <= final_ids:
                raise ValueError(f'Final lost raw line IDs: PDF {n}: {ids-final_ids}')
            for rd in [1, 2]:
                r = read(work / f'round{rd}' / f'{n:03}.json')
                if r['page'] != n or not set(r['corrections']) <= ids:
                    raise ValueError(f'Invalid review page/raw ID: {n}, round {rd}')
                for group in ['additions', 'math_regions']:
                    for z in r.get(group, []):
                        if not bbox_ok(z['bbox'], w, h):
                            raise ValueError(f'Invalid review bbox: {n}, round {rd}')
                issues = r.get('uncertainties', r.get('notes', []))
                if isinstance(issues, str):
                    issues = [issues]
                for issue in issues:
                    findings.append(dict(page=n, round=rd, issue=issue))
            for l in final['lines']:
                if not set(map(str, l.get('source_line_ids', []))) <= final_ids:
                    raise ValueError(f'Broken source-line links: {n}:{l["id"]}')
                if '\ufffd' in l['text'] or '\\n' in l['text']:
                    warnings.append(dict(page=n, line_id=l['id'], issue='replacement character or literal escape'))
                if re.search(r'\d\s*\n\s*[A-Za-zА-Яа-яӘҒҚҢӨҰҮҺІәғқңөұүһі]', l['text']):
                    warnings.append(dict(page=n, line_id=l['id'], issue='number/newline/letter; inspect expression vs prose, never auto-join'))
                if re.search(r'(?<=[А-Яа-яӘҒҚҢӨҰҮҺІәғқңөұүһі])-\s*\n(?=[А-Яа-яӘҒҚҢӨҰҮҺІәғқңөұүһі])', l['text']):
                    warnings.append(dict(page=n, line_id=l['id'], issue='possible typesetting hyphenation; inspect before readability suggestion'))
                if re.match(r'^\s*\d{1,2}\s*[aAbBcCeEhHiIkKmMoOpPtTxX]\s*[).]', l['text']):
                    warnings.append(dict(page=n, line_id=l['id'], issue='possible mixed-case/Latin subtask label; confirm visually, not a formula normalization rule'))
                if not l.get('source_graphic'):
                    for word in re.findall(r'\w+', l['text']):
                        if re.search('[A-Za-z]', word) and re.search('[А-Яа-яӘҒҚҢӨҰҮҺІәғқңөұүһі]', word):
                            warnings.append(dict(page=n, line_id=l['id'], issue='mixed script; visually check prose vs variable/subscript', value=word))
            if not final.get('review'):
                warnings.append(dict(page=n, issue='legacy final has no explicit review provenance; not human approval'))
        # Repeated wording at different positions is NOT automatically a duplicate.
        ls = raw['lines']
        for i, x in enumerate(ls):
            for y in ls[:i]:
                if x['text'] == y['text'] and x['bbox'] == y['bbox']:
                    warnings.append(dict(page=n, issue='identical text+bbox; possible duplicate, inspect scan', ids=[y['id'], x['id']]))
    dup = [v for v in duplicates.values() if len(v) > 1]
    if dup:
        warnings.append(dict(issue='identical full-page pixels; blank pages may legitimately match', pdf_pages=dup))
    result = dict(processed_pages=selected, source_total_pages=q['pages'],
                  full_book=(selected == list(range(1, q['pages'] + 1))),
                  structural_checks_passed=True, textual_accuracy_not_proven=True,
                  human_confirmation_status=q.get('human_confirmation_status', 'not_recorded'),
                  warnings=warnings, unresolved_review_items=findings)
    if a.report:
        put(a.report, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


def export(a):
    """Existing OCR bundle/per-page contract. No fake corrected PDF or modules."""
    work = Path(a.work).resolve()
    q = profile(work)
    selected = scope(work)
    check(argparse.Namespace(work=work, require_final=True, report=None))
    base = Path(a.output).resolve() / (q['book'] + '_数据')
    if base.exists():
        raise FileExistsError('Export destination must be new; existing datasets are immutable')
    book = q['book']
    # Publish into a temporary sibling only after all validation above succeeds.
    stage = base.with_name(base.name + '.partial')
    if stage.exists():
        raise FileExistsError(f'Incomplete prior export retained: {stage}; inspect it or choose a new destination')
    stage.mkdir(parents=True)
    copy(q['source_pdf_path'], stage / '来源' / (book + '.pdf'))
    for n in selected:
        copy(work / 'original' / f'{n:03}.png', stage / '来源/页面' / f'{book}_页{n:03}.png')
    for k, tag in TAGS.items():
        objects = []
        for n in selected:
            src = work / k / f'{n:03}.json'
            objects.append(read(src))
            copy(src, stage / '逐页数据' / tag / f'{book}_页{n:03}_{tag}.json')
        put(stage / f'{book}_{tag}.json', dict(schema_version='ocr-page-bundle/1.0',
            book_id=q['book_id'], kind=k, page_count=len(selected), pdf_total_pages=q['pages'],
            processed_pdf_pages=selected, pages=objects))
    for src in [work / 'source_profile.json', work / 'pages_profile.json', *sorted((work / 'review').glob('*.json'))]:
        copy(src, stage / '校对与检查记录' / (book + '_' + src.name))
    archive_map = []
    for src in sorted((work / 'review').rglob('*')):
        if src.is_file() and (src.suffix == '.log' or 'retained_history' in src.parts):
            target = stage / '校对与检查记录' / '运行附件' / src.relative_to(work / 'review')
            copy(src, target)
            archive_map.append(dict(original_path=str(src), archived_path=target.relative_to(stage).as_posix()))
    put(stage / '校对与检查记录' / (book + '_export_record.json'), dict(
        source_work=str(work), processed_pdf_pages=selected, original_pdf_path='来源/' + book + '.pdf',
        human_confirmation_status=q.get('human_confirmation_status', 'not_recorded'),
        historical_records_are_not_new_confirmation=True, runtime_attachments=archive_map))
    files = [dict(path=p.relative_to(stage).as_posix(), bytes=p.stat().st_size, sha256=sha(p))
             for p in sorted(stage.rglob('*')) if p.is_file()]
    put(stage / f'{book}_checksums.json', dict(algorithm='sha256', files=files))
    stage.rename(base)
    print('EXPORTED', base, '; no Wiki created without a real corrected_pdf')


def handoff(a):
    from PIL import Image
    ds, book, fs = dataset_files(a.dataset)
    bundle = read(fs['final'])
    wp = ds / (book + '_Wiki.json')
    wiki = read(wp) if wp.exists() else None
    lookup = {p['pdf_page_number']: p for p in wiki['pages']} if wiki else {}
    selected = [p['page'] for p in bundle['pages']]
    scans, pp = {}, []
    for p in bundle['pages']:
        n = p['page']
        old = lookup.get(n)
        image = (ds / old['image']).resolve() if old else ds / '来源/页面' / f'{book}_页{n:03}.png'
        sid = (old['id'] if old else f'{bundle["book_id"]}:p{n:03}') + ':scan'
        w, h = Image.open(image).size
        scans[sid] = str(image)
        pp.append(dict(id=old['id'] if old else f'{bundle["book_id"]}:p{n:03}', pdf_page=n,
            printed_page=old.get('printed_page_label') if old else None,
            width=w, height=h, scan_asset_id=sid, scan_path=str(image), scan_sha256=sha(image)))
    out = Path(a.output)
    put(out / 'scans.json', scans)
    put(out / 'pages.json', pp)
    print(f'Downstream temporary scan manifest: {out}; {len(selected)} complete original pages; no units/modules generated')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest='command', required=True)
    s = subs.add_parser('inspect'); s.add_argument('--pdf', required=True); s.set_defaults(fn=inspect)
    s = subs.add_parser('prepare')
    for x in ['pdf', 'book', 'book-id', 'output', 'pages']:
        s.add_argument('--' + x, required=True)
    s.add_argument('--language', choices=['kk-Cyrl', 'ru-Cyrl'], required=True)
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument('--scale', type=float, choices=[2.0]); g.add_argument('--size')
    s.add_argument('--source-uri'); s.add_argument('--retain-native', action='store_true'); s.set_defaults(fn=prepare)
    s = subs.add_parser('replay')
    for x in ['dataset', 'pages', 'output']:
        s.add_argument('--' + x, required=True)
    s.set_defaults(fn=replay)
    s = subs.add_parser('infer'); s.add_argument('--work', required=True); s.add_argument('--pages')
    s.add_argument('--kind', choices=['raw', 'layout', 'both'], default='both')
    s.add_argument('--python', required=True); s.add_argument('--cache', required=True)
    s.add_argument('--det-limit', type=int, choices=[1600, 1800], required=True)
    s.add_argument('--timeout', type=float, default=300); s.add_argument('--retries', type=int, default=1)
    s.add_argument('--workers', type=int, choices=[1, 2], default=1); s.set_defaults(fn=infer)
    s = subs.add_parser('check'); s.add_argument('--work', required=True)
    s.add_argument('--require-final', action='store_true'); s.add_argument('--report'); s.set_defaults(fn=check)
    s = subs.add_parser('export'); s.add_argument('--work', required=True); s.add_argument('--output', required=True); s.set_defaults(fn=export)
    s = subs.add_parser('handoff'); s.add_argument('--dataset', required=True); s.add_argument('--output', required=True); s.set_defaults(fn=handoff)
    a = p.parse_args()
    try:
        a.fn(a)
    except Exception as e:
        print(f'{type(e).__name__}: {e}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
