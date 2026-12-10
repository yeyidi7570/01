"""Validate the Base handoff contract for a structured textbook Lesson."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from lesson import read, require, source_language, validate_content


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def check_delivery(content_file, pending_file, source_file):
    data = read(content_file)
    ids, _ = validate_content(data)
    lesson = data['lesson']
    source = read(source_file)
    require(source.get('translation_storage') == 'inline', 'source.json must declare inline translations')
    require(source.get('translation_origin') == 'reference', 'source.json must identify the reference translation')
    for original in source.get('translation_originals', []):
        path = (source_file.parent / original['path']).resolve()
        require(path.is_relative_to(source_file.parent.resolve()) and path.is_file(),
                f'missing translation original: {original["path"]}')
        require(sha256(path.read_bytes()).hexdigest() == original['sha256'],
                f'translation original checksum mismatch: {original["path"]}')

    pending = set()
    entries = read(pending_file)
    for entry in entries:
        key = entry.get('object_id')
        node = lesson if key == lesson['id'] else ids.get(key)
        require(node is not None and nonblank(entry.get('reason')) and nonblank(entry.get('question_label')),
                f'invalid pending item: {key}')
        printed_label = lesson.get('printed_label', lesson.get('number_as_printed', lesson['number']))
        require(str(entry.get('lesson_label')) == str(printed_label), f'incorrect pending lesson label: {key}')
        refs = entry.get('page_refs')
        require(isinstance(refs, list) and refs, f'pending item needs original page evidence: {key}')
        if node is lesson:
            page_pairs = {(p['pdf_page'], p['printed_page']) for p in data['pages']}
            require(all((r['pdf_page'], r['printed_page']) in page_pairs for r in refs),
                    f'pending title evidence does not match lesson pages: {key}')
        else:
            require(all(r in node.get('page_refs', []) for r in refs),
                    f'pending evidence differs from object page references: {key}')
        require(entry.get('review_status') == node.get('review_status'),
                f'pending record must preserve object review status: {key}')
        pending.add(key)

    require(nonblank(lesson.get('title_zh')) or lesson['id'] in pending, 'missing Chinese Lesson title')
    require('title_zh_reference' not in lesson and 'zh' not in lesson, 'legacy Chinese Lesson title field')
    source_key = f'text_{source_language(data)}'
    instructions = set()
    for key, node in ids.items():
        kind = node.get('type')
        role = node.get('role')
        require('text_zh_reference' not in node, f'legacy Chinese text field: {key}')
        if 'text_zh' in node:
            require(isinstance(node['text_zh'], str), f'invalid Chinese text: {key}')
        source_text = node.get(source_key)
        if (kind == 'text' or 'row' in node and 'column' in node) and isinstance(source_text, str):
            if re.search(r'[А-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүҺһІі]{2,}', source_text):
                require(nonblank(node.get('text_zh')) or key in pending, f'missing inline Chinese text: {key}')
        if role in {'prompt', 'task_prompt'}:
            require(key in pending, f'unreviewed legacy prompt: {key}')
        if role != 'instruction':
            continue
        require(kind == 'text' and nonblank(node.get(source_key)), f'invalid instruction text: {key}')
        owner = ids.get(node.get('parent_id'), {})
        require(owner.get('type') in {'module', 'subtask'} and owner.get('content_order', []).count(key) == 1,
                f'instruction needs one placement directly under its task: {key}')
        require(node.get('page_refs'), f'instruction needs source page evidence: {key}')
        require(nonblank(node.get('text_zh')) or key in pending, f'instruction needs inline Chinese: {key}')
        identity = (owner['id'], ' '.join(node[source_key].split()))
        require(identity not in instructions, f'duplicate instruction under {owner["id"]}: {key}')
        instructions.add(identity)

    return {'lesson_id': lesson['id'], 'data_version': data['data_version'], 'objects': len(ids),
            'instructions': len(instructions), 'pending_items': len(entries),
            'translation_originals_verified': len(source.get('translation_originals', [])),
            'review_status': data['review_status'], 'status': 'passed'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ('content', 'pending', 'source'):
        parser.add_argument(f'--{flag}', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = check_delivery(args.content, args.pending, args.source)
    except (ValueError, TypeError, KeyError, OSError) as error:
        parser.exit(1, f'Error: {error}\n')
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
