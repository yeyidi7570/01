#!/usr/bin/env python3
"""Plan, render and validate textbook Lesson packages; no OCR or Git mutations."""
import argparse
import base64
import hashlib
from html import escape
from html.parser import HTMLParser
from io import BytesIO
import json
from pathlib import Path
import re
import sys
import unicodedata

ASSETS = Path(__file__).resolve().parents[1] / 'assets' / 'review'
SOURCE_LANGUAGES = ('kk', 'ru')
MAX_BYTES = 100 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def integer(value):
    return type(value) is int


def validate_vertical_layout(layout, object_id):
    issue = f'invalid vertical grid: {object_id}'
    columns = layout['columns']
    units = layout['units']
    rows = layout['rows']
    indent = layout.get('indent_em', 0)
    require(type(indent) in (int, float) and 0 <= indent <= 10, issue)
    names = [column['id'] for column in columns]
    require(names and len(names) == len(set(names)) and all(isinstance(name, str) and name for name in names),
            issue)
    places = [column['place'] for column in columns if 'place' in column]
    require(all(integer(place) and re.fullmatch(r'10*', str(place)) for place in places)
            and places == sorted(set(places), reverse=True), issue)
    require(all(isinstance(text, str) and text.strip() for text in units.values()), issue)
    roles = [row['role'] for row in rows]
    operation_rows = [role for role in roles if role != 'annotation']
    long_division = layout.get('kind') == 'long_division'
    if long_division:
        require(operation_rows[:2] == ['division_header', 'quotient'] and operation_rows[-1] == 'result'
                and set(operation_rows[2:-1]) <= {'rule','partial','subtract'}, issue)
    else:
        require(operation_rows[0:2] == ['upper_operand', 'lower_operand']
                and operation_rows[-2:] == ['rule', 'result']
                and all(role == 'lower_operand' for role in operation_rows[2:-2]), issue)
    operator = layout['given']['operator']
    operands = layout['given']['operands']
    require(operator in ('+', '−', '×', '÷') and (operator == '÷' if long_division else True)
            and len(operands) == (2 if long_division else operation_rows.count('lower_operand')+1) and all(
        amounts and all(integer(amount['value']) and amount['value'] >= 0 and
                        (amount.get('unit') is None or amount['unit'] in units)
                        for amount in amounts) for amounts in operands), issue)
    positions = {name: i for i, name in enumerate(names)}
    for row in rows:
        end = 0
        for cell in row['cells']:
            start = positions.get(cell['column'], -1)
            span = cell.get('span', 1)
            require(integer(span) and span > 0 and end <= start and start + span <= len(names), issue)
            end = start + span
            kind, value = cell['kind'], cell.get('value')
            if kind == 'digit':
                valid = 'place' in columns[start] and integer(value) and 0 <= value <= 9
            elif kind == 'number':
                valid = integer(value) and value >= 0
            elif kind == 'unit':
                valid = value in units
            elif kind == 'operator':
                valid = (row['role'] == 'lower_operand' and value == operator
                         or long_division and row['role'] in ('quotient','subtract') and value == '−')
            elif kind == 'relation':
                valid = row['role'] == 'result' and value == '='
            elif kind == 'marker':
                valid = row['role'] == 'annotation' and isinstance(value, str) and bool(value.strip())
            elif kind in ('division_bar', 'quotient_digit', 'remainder_label'):
                valid = long_division and (
                    kind == 'division_bar' and row['role'] in ('division_header','quotient') and value is None
                    or kind == 'quotient_digit' and row['role'] == 'quotient' and integer(value) and 0 <= value <= 9
                    or kind == 'remainder_label' and row['role'] == 'result' and isinstance(value, str) and bool(value.strip()))
            else:
                valid = kind in ('blank', 'rule') and value is None
            require(valid and (kind == 'rule') == (row['role'] == 'rule')
                    and (span == 1 or kind in ('rule', 'blank', 'marker')), issue)
        require(row['cells'] and (row['role'] != 'rule' or len(row['cells']) == 1), issue)
    if not long_division:
        require(sum(cell['kind'] == 'operator' for row in rows for cell in row['cells']) == 1, issue)


def selected_lessons(selector, available):
    aliases = {}
    for number, entry in available.items():
        label = str(entry.get('label', number))
        match = re.fullmatch(r'([0-9]+)(?:\s*[-–—]\s*([0-9]+))?', label)
        require(match is not None, f'invalid printed lesson label: {label}')
        first, last = int(match[1]), int(match[2] or match[1])
        require(0 < first == number <= last, f'label does not match lesson start: {label}')
        for printed in range(first, last + 1):
            require(printed not in aliases, f'overlapping printed lesson number: {printed}')
            aliases[printed] = number
    if selector == 'all':
        require(bool(available), 'all requires --catalog with confirmed boundaries')
        return sorted(available)
    numbers = set()
    for part in re.split(r'[,，]', selector):
        match = re.fullmatch(r'\s*([0-9]+)(?:\s*[-–—]\s*([0-9]+))?\s*', part)
        require(match is not None, f'invalid lesson selection: {part}')
        first, last = int(match[1]), int(match[2] or match[1])
        require(0 < first <= last, f'invalid lesson range: {part}')
        if available:
            require(last-first+1 <= len(aliases), f'lesson range outside catalog: {part}')
        numbers.update(range(first, last + 1))
    require(not available or numbers <= aliases.keys(), 'some selected lessons are outside the catalog')
    return sorted({aliases.get(number, number) for number in numbers})


def catalog(path):
    result = {}
    if path:
        for entry in read(path)['lessons']:
            n, pages, printed = (entry[k] for k in ('number', 'pdf_pages', 'printed_pages'))
            require(integer(n) and n > 0 and n not in result, 'invalid or duplicate catalog lesson number')
            require(pages and all(integer(p) and p > 0 for p in pages)
                    and pages == sorted(set(pages)) and len(pages) == len(printed)
                    and entry['title_kk'] and entry['boundary_evidence'],
                    f'missing or invalid boundary evidence for lesson {n}')
            result[n] = entry
    return result


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def plan(args):
    require(args.book not in ('', '.', '..') and '/' not in args.book and '\\' not in args.book,
            'use the full textbook directory name as one path component')
    base = args.repo.resolve() / 'structured_textbooks'
    book = base / args.book
    require(book.is_dir() and book.resolve().parent == base.resolve(), f'textbook directory missing: {book}')
    known = catalog(args.catalog)
    results = []
    for n in selected_lessons(args.lessons, known):
        slug = f'lesson_{n:03}'
        dst = book / '01_segmentation' / slug
        review = book / '02_segmentation_review' / slug
        present = [name for name in ('content.json','review_zh.html','review_kk.html','review_ru.html')
                   if (dst / name).is_file()]
        state = 'rerun_candidate' if args.rerun and present else 'inspect_existing' if present else 'new'
        results.append(dict(lesson=slug, path=str(dst), action=state, existing_files=present,
                            boundary=known.get(n), feedback={str(p.relative_to(book)):sha(p)
                            for p in sorted(review.rglob('*.json')) if p.is_file()}))
    print(json.dumps(results, ensure_ascii=False, indent=2))


def validate_content(data, *, allow_legacy_material_links=False):
    lesson = data['lesson']
    source = source_language(data)
    require(data['data_version'] and data['book']['id'] and data['book']['title_kk']
            and lesson['id'] and lesson['title_kk'] and integer(lesson['number']) and lesson['number'] > 0,
            'missing book, Lesson or version metadata')
    if 'title_zh' in lesson:
        require(isinstance(lesson['title_zh'], str) and lesson['title_zh'].strip(), 'invalid Chinese Lesson title')
    require(data['review_status'] == lesson['review_status'] == 'pending_review',
            'initial segmentation must be pending_review')
    require(lesson['boundary_evidence'] and data['source'] and lesson['units'],
            'missing source, Lesson boundary evidence or visual units')
    note_badges = set(data['schema_rules']['instructional_note_badges'])
    require(bool(note_badges), 'missing confirmed Instructional Note badges')
    pages = {p['pdf_page']:p for p in data['pages']}
    ids = {}
    unit_owners = {}
    subtask_owners = {}
    scans = set()
    require(pages and list(pages) == sorted(pages) and len(pages) == len(data['pages'])
            and all(integer(p) and p > 0 for p in pages), 'invalid or duplicate PDF pages')
    require(lesson['pdf_page_range'] == [min(pages), max(pages)], 'PDF range does not match pages')
    if 'printed_page_range' in lesson:
        require(lesson['printed_page_range'] == [pages[min(pages)]['printed_page'], pages[max(pages)]['printed_page']],
                'printed range does not match pages')
    for p in pages.values():
        require(all(integer(p[k]) and p[k] > 0 for k in ('width','height')), 'invalid scan dimensions')
        require(p['scan_asset_id'] not in scans and p['scan_asset_id'] and p['scan_path'], 'invalid scan reference')
        scans.add(p['scan_asset_id'])

    def register(obj):
        key = obj['id']
        require(isinstance(key,str) and key and key not in ids, f'duplicate or missing object ID: {key!r}')
        if 'text_zh' in obj:
            require(isinstance(obj['text_zh'], str), f'invalid Chinese translation: {key}')
        ids[key] = obj

    def location(ref):
        p = pages[ref['pdf_page']]
        box = ref['bbox']
        require(ref['scan_asset_id'] == p['scan_asset_id'] and ref['printed_page'] == p['printed_page'],
                f'conflicting page reference: {ref}')
        require(len(box)==4 and all(integer(x) for x in box), f'invalid box: {ref}')
        x,y,r,b = box
        require(0 <= x < r <= p['width'] and 0 <= y < b <= p['height'], f'box outside scan: {ref}')

    for p in pages.values():
        register(p)
    for ref in data.get('crop_assets',{}).values():
        location(ref)

    def visit(items, order, parent, owner=None, subtask=None):
        require(order == [o['id'] for o in items], f'content_order mismatch for {parent}')
        for o in items:
            register(o)
            require(o['parent_id'] == parent and o['page_refs'] and o['review_status'], f'missing parent, region or status: {o["id"]}')
            for ref in o['page_refs']:
                location(ref)
            kind = o['type']
            original_text = o.get(f'text_{source}', o.get('text_kk', ''))
            item_owner = o['id'] if kind in ('module', 'instructional_note') else owner
            item_subtask = o['id'] if kind == 'subtask' else subtask
            unit_owners[o['id']] = item_owner
            subtask_owners[o['id']] = item_subtask
            if kind == 'instructional_note':
                require(parent==lesson['id'] and o['instructional_note_badge'] in note_badges, f'invalid Note: {o["id"]}')
            if kind == 'module_badge' and o.get('badge_origin')=='lesson_inherited':
                is_self_check = lesson['title_kk'].strip().upper()=='ӨЗІҢДІ ТЕКСЕР' or lesson.get('self_check') is True
                require(is_self_check and original_text.strip().upper()=='ӨЗІҢДІ ТЕКСЕР',
                        f'unjustified inherited Badge: {o["id"]}')
            if kind == 'subtask_number':
                text = original_text.strip()
                letters = [c for c in text if c.isalpha()]
                require(all('CYRILLIC' in unicodedata.name(c, '') for c in letters)
                        and (all(c.isupper() for c in letters)
                             or text == o.get('printed_label_kk') and all(c.islower() for c in letters)),
                        f'invalid Cyrillic subtask number: {o["id"]}')
            if o.get('crop_asset_id'):
                require(o['crop_asset_id'] in data['crop_assets'], f'missing crop asset: {o["id"]}')
            vertical = o.get('vertical') or {}
            if 'fraction' in o:
                fraction = o['fraction']
                require(kind == 'formula' and not vertical and original_text
                        and isinstance(fraction,dict) and fraction.get('notation') == 'stacked'
                        and integer(fraction.get('numerator')) and integer(fraction.get('denominator'))
                        and fraction['denominator'] > 0, f'invalid stacked fraction: {o["id"]}')
            if 'layout' in vertical:
                require(kind == 'formula' and original_text and o.get('crop_asset_id'),
                        f'vertical grid needs a transcription and reference crop: {o["id"]}')
                validate_vertical_layout(vertical['layout'], o['id'])
            sequence=o.get('worked_sequence')
            if sequence:
                require(kind=='example' and bool(sequence['description_kk'])
                        and sequence['crop_asset_id'] in data['crop_assets']
                        and sequence['steps']==o.get('content_order')
                        and all(len(path)>1 and set(path)<=set(sequence['steps'])
                                for path in sequence.get('relationships',[])),
                        f'invalid worked calculation sequence: {o["id"]}')
            if 'exercise_input_ids' in o:
                children = o.get('elements', [])
                input_ids = o['exercise_input_ids']
                require(kind == 'module' and isinstance(input_ids, list) and input_ids,
                        f'invalid exercise input group: {o["id"]}')
                order = o['content_order']
                require(input_ids[0] in order, f'unknown exercise input: {o["id"]}')
                start = order.index(input_ids[0])
                group = children[start:start + len(input_ids)]
                require(input_ids == [item['id'] for item in group]
                        and len(set(input_ids)) == len(input_ids)
                        and all(item['type'] == 'text' and item.get('role') == 'number_bank' for item in group),
                        f'exercise inputs must be consecutive direct number-bank items: {o["id"]}')
            if kind == 'informative_image':
                require(o.get('crop_asset_id') and (o.get('structured_description') or o.get('review_flags')),
                        f'image needs a crop and description or a review flag: {o["id"]}')
            if kind == 'table' and 'cells' in o:
                occupied=set()
                require(all(integer(o[k]) and o[k]>0 for k in ('row_count','column_count')), f'invalid table: {o["id"]}')
                for cell in o['cells']:
                    register(cell)
                    r,c,rs,cs=(cell[k] for k in ('row','column','rowspan','colspan'))
                    require(all(integer(v) for v in (r,c,rs,cs)) and rs>0 and cs>0
                            and 0<=r<r+rs<=o['row_count'] and 0<=c<c+cs<=o['column_count'], f'invalid cell span: {cell["id"]}')
                    span={(i,j) for i in range(r,r+rs) for j in range(c,c+cs)}
                    require(not occupied & span, f'overlapping cell: {cell["id"]}')
                    occupied.update(span)
                    for ref in cell.get('page_refs',[]):
                        location(ref)
                require(len(occupied)==o['row_count'] * o['column_count'], f'cells do not cover grid: {o["id"]}')
            if kind == 'table' and 'cells' not in o:
                require(o.get('crop_asset_id') and o.get('review_flags'), f'unresolved table needs a crop and review flag: {o["id"]}')
            visit(o.get('elements',[]),o.get('content_order',[]),o['id'],item_owner,item_subtask)

    visit(lesson['units'],lesson['content_order'],lesson['id'])
    for link in lesson['teaching_links']:
        origin, target = link['from_id'], link['to_id']
        relationship = link['relationship']
        require(link['parent_id'] in ids and link.get('type') == 'teaching_link'
                and origin in unit_owners and target in unit_owners
                and origin != target and link.get('rationale_kk')
                and link['page_refs'] and link['review_status'], f'invalid teaching link: {link["id"]}')
        origin_owner, target_owner = unit_owners[origin], unit_owners[target]
        origin_kind = ids[origin_owner]['type'] if origin_owner else None
        target_kind = ids[target_owner]['type'] if target_owner else None
        require((relationship == 'supports' and (origin_kind, target_kind) == ('instructional_note', 'module'))
                or (relationship == 'uses_as_material' and origin_kind == 'module'),
                f'invalid teaching link direction ({relationship}): {link["id"]}: {origin} -> {target}')
        origin_subtask, target_subtask = subtask_owners[origin], subtask_owners[target]
        crosses_subtasks = origin_subtask and target_subtask and origin_subtask != target_subtask
        require(allow_legacy_material_links or relationship != 'uses_as_material'
                or origin_owner != target_owner or crosses_subtasks,
                f'uses_as_material must cross Module or Subtask boundaries: {link["id"]}: {origin} -> {target}')
        for ref in link['page_refs']:
            location(ref)
        register(link)
    suggestions = {}
    for o in data['ocr_suggestions']:
        require(o['id'] not in suggestions and o['id'] not in ids and o['object_id'] in ids
                and o['reason_kk'] and o['review_status'] and o['page_refs'], f'invalid OCR suggestion: {o["id"]}')
        for ref in o['page_refs']:
            location(ref)
        suggestions[o['id']] = o['object_id']
    require(suggestions == {sid:o['id'] for o in ids.values() for sid in o.get('ocr_suggestion_ids',[])},
            'OCR suggestion references do not match evidence records')
    return ids, scans | set(data.get('crop_assets',{}))


class ReviewHTML(HTMLParser):
    """Collect the data-bearing scripts and check the offline document shell."""
    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.sections = {}
        self.lang = None
        self.csp = None
        self.current = None
        self.ids = set()
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if 'id' in values:
            require(values['id'] not in self.ids, f'duplicate HTML ID: {values["id"]}')
            self.ids.add(values['id'])
        if tag == 'html':
            self.lang = values.get('lang')
        if tag == 'meta' and values.get('http-equiv', '').lower() == 'content-security-policy':
            self.csp = values.get('content')
        require(not ({'src','srcset','poster','data','background'} & values.keys())
                and tag not in {'link','iframe','base','object','embed'},
                f'non-inline resource reference: {tag}')
        if tag in ('script', 'style'):
            key = values.get('id', tag)
            require(key not in self.sections, f'duplicate HTML section: {key}')
            self.sections[key] = ''
            self.current = key

    def handle_data(self, data):
        if self.current:
            self.sections[self.current] += data

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self.current = None


def validate_review_history(data, ids, history):
    revision = data.get('review_revision')
    if not revision:
        require(history is None, 'review history requires version mapping')
        return
    source_version = revision['source_version']
    require(isinstance(source_version, str) and source_version and source_version != data['data_version'],
            'invalid revision source version')
    checksum = revision.get('submission_sha256')
    require((history is None and checksum is None) or
            (history is not None and isinstance(checksum, str) and re.fullmatch(r'[a-f0-9]{64}', checksum)),
            'review archive and submission checksum must match')
    source_ids = set(revision['source_object_ids'])
    equivalent = set(revision['equivalent_object_ids'])
    require(equivalent <= source_ids & ids.keys(), 'unknown equivalent object')
    versions = {source_version: source_ids}
    for version, ancestor in revision.get('ancestors', {}).items():
        ancestor_ids = set(ancestor['source_object_ids'])
        require(version and version not in (data['data_version'], source_version)
                and set(ancestor['equivalent_object_ids']) <= ancestor_ids & equivalent,
                'invalid ancestor version or equivalent object')
        versions[version] = ancestor_ids
    if history is None:
        require(not revision['addressed_record_ids'] and 'submission_version' not in revision,
                'addressed issues and a submission version require original review history')
        return
    submission_version = revision.get('submission_version', source_version)
    require(submission_version in versions and history['schema_version'] == 'textbook-review/4.0'
            and history['data_version'] == submission_version and history['textbook_id'] == data['book']['id']
            and history['lesson_id'] == data['lesson']['id'],
            'review package does not match the declared submission version')
    records = history['records']
    ancestors = history.get('prior_records', [])
    require(isinstance(records, list) and isinstance(ancestors, list), 'review records must be lists')
    by_record = {}
    for record, permitted in [(r, {submission_version: versions[submission_version]}) for r in records] + [
        (r, versions) for r in ancestors
    ]:
        record_id = record['record_id']
        require(isinstance(record_id, str) and record_id and record_id not in by_record
                and record['object_id'] in permitted.get(record['data_version'], ())
                and all(record[key] == history[key] for key in ('textbook_id','lesson_id','schema_version'))
                and record['status'] in ('approved','issue','unable_to_verify')
                and record['interface_language'] in ('zh', *SOURCE_LANGUAGES)
                and record['review_scope'] in ('textbook','auxiliary_translation','page_omission')
                and all(isinstance(record[key], list) for key in ('supersedes','changes','source_locations')),
                f'invalid prior review record: {record_id}')
        by_record[record_id] = record
    require(all(record_id in by_record and by_record[record_id]['status'] == 'issue'
                for record_id in revision['addressed_record_ids']), 'addressed record must identify an original issue')


def validate_current_review(data, ids, package):
    if package is None:
        return
    identity = dict(textbook_id=data['book']['id'], lesson_id=data['lesson']['id'],
                    data_version=data['data_version'], schema_version='textbook-review/4.0')
    require(all(package.get(k) == v for k, v in identity.items())
            and isinstance(package.get('records'), list) and not package.get('prior_records'),
            'invalid current-version review package')
    seen = set()
    for record in package['records']:
        record_id = record['record_id']
        require(isinstance(record_id, str) and record_id and record_id not in seen
                and all(record.get(k) == v for k, v in identity.items())
                and record['object_id'] in ids and record['status'] in ('approved','issue','unable_to_verify')
                and all(isinstance(record[k], list) for k in ('changes','supersedes','source_locations')),
                f'invalid current-version record: {record_id}')
        seen.add(record_id)


def source_language(data):
    language = data['book'].get('language', 'kk')
    require(isinstance(language, str), 'reviewer language must be a language tag')
    primary = language.split('-', 1)[0].lower()
    require(primary in SOURCE_LANGUAGES, f'unsupported reviewer language: {language}')
    return primary


def package_file(directory, name):
    path = directory / name
    require(path.is_file() and 0 < path.stat().st_size <= MAX_BYTES,
            f'missing, empty or oversized file: {path}')
    return path


def read_package(directory, allow_legacy=False, *, allow_legacy_material_links=False):
    raw=package_file(directory, 'content.json').read_bytes()
    data=json.loads(raw)
    ids, asset_ids=validate_content(data,allow_legacy_material_links=allow_legacy_material_links)
    slug=f'lesson_{data["lesson"]["number"]:03}'
    if re.fullmatch(r'lesson_\d+', directory.name):
        require(directory.name==slug, f'folder name must be {slug}')
    paired={}
    editions={}
    source = source_language(data)
    edition = source
    if allow_legacy and source == 'ru' and not (directory/'review_ru.html').exists():
        edition = 'kk'
    for lang in ('zh', edition):
        existing=package_file(directory, f'review_{lang}.html').read_text(encoding='utf-8')
        html=ReviewHTML(existing)
        require(html.lang==lang and html.csp and "default-src 'none'" in html.csp, f'invalid offline shell: {lang}')
        require(allow_legacy or {'cards','review-scroll'} <= html.ids, f'continuous reviewer missing: {lang}')
        require(json.loads(html.sections['dataset'])==data, f'embedded dataset does not match content.json: {lang}')
        assets=json.loads(html.sections['assets'])
        require(set(assets)==asset_ids, f'embedded asset IDs do not match content.json: {lang}')
        payloads={}
        for asset, uri in assets.items():
            prefix, sep, b64=uri.partition(',')
            require(sep and prefix in {'data:image/png;base64','data:image/jpeg;base64','data:image/webp;base64'},
                    f'invalid inline image: {asset}')
            payloads[asset]=base64.b64decode(b64,validate=True)
            require(payloads[asset], f'empty embedded image: {asset}')
        for p in data['pages']:
            if p.get('scan_sha256'):
                require(hashlib.sha256(payloads[p['scan_asset_id']]).hexdigest()==p['scan_sha256'],
                        f'embedded scan checksum mismatch: {p["scan_asset_id"]}')
        prior=json.loads(html.sections.get('prior-review','null'))
        validate_review_history(data,ids,prior)
        current=json.loads(html.sections.get('current-review','null'))
        validate_current_review(data,ids,current)
        behavior=(assets,html.sections['script'],html.sections['style'],prior,current)
        aux=json.loads(html.sections['translations'])
        require(lang=='zh' or not aux, 'source-language page must not depend on Chinese translations')
        paired[lang]=behavior
        editions[lang]=(existing,aux)
    require(paired['zh']==paired[edition], 'both editions must embed identical assets and logic')
    stats=dict(lesson_id=data['lesson']['id'], objects=len(ids), assets=len(asset_ids),
                notes=sum(o.get('type')=='instructional_note' for o in ids.values()),
                modules=sum(o.get('type')=='module' for o in ids.values()),
                ocr_suggestions=len(data['ocr_suggestions']))
    assets,_,_,prior,current=paired['zh']
    return raw,data,editions,assets,prior,current,stats


def audit_package(directory, allow_legacy=False, *, allow_legacy_material_links=False):
    return read_package(directory,allow_legacy,allow_legacy_material_links=allow_legacy_material_links)[-1]


def script_json(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',',':'), allow_nan=False).replace('<','\\u003c')


def render(args):
    from PIL import Image

    raw=args.content.read_bytes()
    data=json.loads(raw)
    ids,_=validate_content(data)
    translations=read(args.translations) if args.translations else {}
    permitted=set(ids)
    permitted.update(o['id'] for o in data['ocr_suggestions'])
    permitted.update(f'{o["id"]}#worked_sequence' for o in ids.values() if o.get('worked_sequence'))
    permitted.update(f'{o["id"]}#{flag["code"]}' for o in ids.values() for flag in o.get('review_flags',[]))
    if args.translations:
        require(translations.get('title') and isinstance(translations.get('objects'),dict)
                and set(translations['objects']) <= permitted
                and all(isinstance(s,str) and s.strip() for s in translations['objects'].values()),
                'invalid Chinese auxiliary translations or unknown object IDs')
    else:
        lesson = data['lesson']
        require(lesson.get('title_zh') or lesson.get('review_flags'),
                'include the Chinese Lesson title in content.json or flag the unresolved title')
    prior=read(args.prior_review) if args.prior_review else None
    validate_review_history(data,ids,prior)
    if args.prior_review:
        require(sha(args.prior_review)==data['review_revision']['submission_sha256'],
                'prior review checksum differs from revision metadata')
    paths=read(args.scans)
    require(set(paths)=={p['scan_asset_id'] for p in data['pages']}, 'scan manifest must match the Lesson scan IDs')
    imgs, images={}, {}
    def embed(fmt, blob):
        mime={'PNG':'png','JPEG':'jpeg','WEBP':'webp'}[fmt]
        return f'data:image/{mime};base64,' + base64.b64encode(blob).decode('ascii')
    for p in data['pages']:
        id_=p['scan_asset_id']
        blob=(args.scans.parent/paths[id_]).read_bytes()
        if p.get('scan_sha256'):
            require(hashlib.sha256(blob).hexdigest()==p['scan_sha256'], f'incorrect input scan checksum: {id_}')
        with Image.open(BytesIO(blob)) as im:
            require(im.size==(p['width'],p['height']), f'input scan size differs from coordinates: {id_}')
            images[id_]=embed(im.format,blob)
            imgs[id_]=im.copy()
    for id_, ref in data.get('crop_assets',{}).items():
        require(id_ not in images, f'duplicate asset ID: {id_}')
        with BytesIO() as stream:
            im=imgs[ref['scan_asset_id']].crop(tuple(ref['bbox']))
            if im.mode=='CMYK':
                im=im.convert('RGB')
            im.save(stream,format='PNG',optimize=True)
            images[id_]=embed('PNG',stream.getvalue())
    pages=review_pages(data,images,translations,prior)
    print(json.dumps(write_package(args.output,raw,pages),ensure_ascii=False))


def review_pages(data, images, translations, prior, current=None):
    html=(ASSETS/'page.html').read_text(encoding='utf-8')
    fields=dict(DATA=script_json(data),IMAGES=script_json(images),PRIOR=script_json(prior),CURRENT=script_json(current),
                CSS=(ASSETS/'review.css').read_text(encoding='utf-8'),
                JS=(ASSETS/'review.js').read_text(encoding='utf-8'))
    for key in (*fields,'LANG','TITLE','AUX'):
        require(html.count(f'@@{key}@@')==1, f'bad template marker: {key}')
    pages={}
    for lang in ('zh', source_language(data)):
        values=dict(fields,LANG=lang,TITLE=escape(data['lesson']['title_kk']),
                    AUX=script_json(translations if lang == 'zh' else {}))
        pages[lang]=re.sub(r'@@([A-Z]+)@@',lambda m:values[m[1]],html)
    return pages


def write_package(output, raw, pages):
    require(not output.exists(), 'output exists; choose a fresh staging directory')
    output.mkdir()
    (output/'content.json').write_bytes(raw)
    for lang,page in pages.items():
        (output/f'review_{lang}.html').write_text(page,encoding='utf-8')
    return audit_package(output)


def refresh_review(args):
    raw,data,editions,images,prior,current,stats=read_package(args.lesson_dir,allow_legacy=True)
    if args.current_review:
        current=read(args.current_review)
        ids,_=validate_content(data)
        validate_current_review(data,ids,current)
    pages=review_pages(data,images,editions['zh'][1],prior,current)
    current=pages=={lang:edition[0] for lang,edition in editions.items()}
    if current:
        action='current'
    elif args.output:
        write_package(args.output,raw,pages)
        action='staged'
    else:
        action='refresh_needed'
    print(json.dumps({**stats,'action':action},ensure_ascii=False))


def compare(args):
    old = read(args.old)
    new = read(args.new)
    require(old['book']['id']==new['book']['id'] and old['lesson']['id']==new['lesson']['id']
            and old['lesson']['number']==new['lesson']['number'], 'different Lesson identity')
    a,_=validate_content(old,allow_legacy_material_links=True)
    b,_=validate_content(new)
    shared=a.keys() & b.keys()
    def own(obj):
        return {k:v for k,v in obj.items() if k not in ('elements','cells')}
    changed={k for k in shared if own(a[k])!=own(b[k])}
    print(json.dumps(dict(old_version=old['data_version'],new_version=new['data_version'],
        unchanged=sorted(shared-changed),changed=sorted(changed),removed=sorted(a.keys()-b.keys()),
        added=sorted(b.keys()-a.keys())),ensure_ascii=False,indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    p=sub.add_parser('plan',help='read-only inventory for a textbook and Lesson selection')
    p.add_argument('--repo',type=Path,default=Path.cwd())
    p.add_argument('--book',required=True)
    p.add_argument('--lessons',required=True,help='e.g. 2, 5-8, 2,5-8, or all')
    p.add_argument('--catalog',type=Path)
    p.add_argument('--rerun',action='store_true')
    r=sub.add_parser('render',help='render three artifacts to a new staging directory from confirmed input data')
    for name in ('content','scans','output'):
        r.add_argument(f'--{name}',type=Path,required=True)
    r.add_argument('--translations',type=Path,help='auxiliary translations for an archived package')
    r.add_argument('--prior-review',type=Path,help='unchanged submission for a revised Lesson')
    u=sub.add_parser('refresh-review',help='inspect or stage current review HTML from the archived package')
    u.add_argument('--lesson-dir',type=Path,required=True)
    u.add_argument('--output',type=Path,help='new staging directory; omit for inspection only')
    u.add_argument('--current-review',type=Path,help='archive of records for the same data version')
    c=sub.add_parser('check',help='check content, assets and bilingual embedded parity')
    c.add_argument('--lesson-dir',type=Path,required=True)
    c.add_argument('--allow-legacy-review',action='store_true')
    c.add_argument('--allow-legacy-material-links',action='store_true',
                   help='inspect an archived package with material links inside a single task scope')
    d=sub.add_parser('compare',help='list stable, changed, removed and added IDs; no migration')
    d.add_argument('--old',type=Path,required=True)
    d.add_argument('--new',type=Path,required=True)
    args=parser.parse_args()
    try:
        if args.command=='plan':
            plan(args)
        elif args.command=='render':
            render(args)
        elif args.command=='refresh-review':
            refresh_review(args)
        elif args.command=='check':
            print(json.dumps(audit_package(args.lesson_dir,args.allow_legacy_review,
                                           allow_legacy_material_links=args.allow_legacy_material_links),ensure_ascii=False))
        else:
            compare(args)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, ImportError) as err:
        parser.exit(1,f'Error: {err}\n')


if __name__=='__main__':
    main()
