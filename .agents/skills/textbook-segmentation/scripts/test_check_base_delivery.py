"""Exercise the Base handoff validation with the checked-in Lesson example."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from check_base_delivery import check_delivery


EXAMPLE = Path(__file__).resolve().parents[1] / 'examples' / 'math-2023-part4-lesson-133'


class BaseDeliveryTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((EXAMPLE / 'content.json').read_bytes())
        self.pending = json.loads((EXAMPLE / 'pending.json').read_bytes())
        self.module = next(node for node in self.data['lesson']['units'] if node.get('module_number') == 6)
        self.subtask = next(node for node in self.module['elements'] if node['type'] == 'subtask')
        self.instruction = next(node for node in self.subtask['elements'] if node.get('role') == 'instruction')

    def check(self):
        with TemporaryDirectory() as tmp:
            content = Path(tmp) / 'content.json'
            pending = Path(tmp) / 'pending.json'
            content.write_text(json.dumps(self.data))
            pending.write_text(json.dumps(self.pending))
            return check_delivery(content, pending, EXAMPLE / 'source.json')

    def test_example_preserves_review_state(self):
        result = self.check()
        self.assertEqual(result['instructions'], 12)
        self.assertEqual(result['translation_originals_verified'], 1)
        self.assertEqual(result['review_status'], 'pending_review')

    def test_instruction_cannot_be_owned_by_another_text_node(self):
        owner = next(node for node in self.subtask['elements'] if node['id'].endswith(':body'))
        self.subtask['elements'].remove(self.instruction)
        self.subtask['content_order'].remove(self.instruction['id'])
        self.instruction['parent_id'] = owner['id']
        owner['elements'] = [self.instruction]
        owner['content_order'] = [self.instruction['id']]
        with self.assertRaisesRegex(ValueError, 'directly under its task'):
            self.check()

    def test_missing_translation_requires_review_evidence(self):
        self.instruction.pop('text_zh')
        with self.assertRaisesRegex(ValueError, 'missing inline Chinese'):
            self.check()

    def test_duplicate_instruction_is_rejected(self):
        duplicate = dict(self.instruction, id=self.instruction['id'] + ':copy')
        self.subtask['elements'].append(duplicate)
        self.subtask['content_order'].append(duplicate['id'])
        with self.assertRaisesRegex(ValueError, 'duplicate instruction'):
            self.check()

    def test_pending_evidence_must_match_original_page(self):
        self.pending[0]['page_refs'][0]['printed_page'] = '13'
        with self.assertRaisesRegex(ValueError, 'pending evidence differs'):
            self.check()


if __name__ == '__main__':
    unittest.main()
