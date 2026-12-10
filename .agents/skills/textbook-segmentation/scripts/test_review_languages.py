"""Regression checks for printed lesson selection and source-language review pages."""

import json
import unittest

from lesson import ReviewHTML, review_pages, selected_lessons


class PrintedLessonSelectionTests(unittest.TestCase):
    def test_either_printed_number_selects_one_unit(self):
        catalog = {6: {'label': '6–7'}, 8: {'label': '8–9'}, 10: {}}
        self.assertEqual(selected_lessons('7', catalog), [6])
        self.assertEqual(selected_lessons('6,7,8-9', catalog), [6, 8])
        self.assertEqual(selected_lessons('all', catalog), [6, 8, 10])

    def test_ambiguous_printed_numbers_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'overlapping printed lesson number: 7'):
            selected_lessons('all', {6: {'label': '6–7'}, 7: {}})


class ReviewLanguagesTests(unittest.TestCase):
    def test_source_tag_selects_native_page_with_shared_data(self):
        for tag, expected in ((None, 'kk'), ('kk-Cyrl', 'kk'), ('ru', 'ru'), ('ru-KZ', 'ru')):
            with self.subTest(tag=tag):
                data = {'book': {'language': tag} if tag else {}, 'lesson': {'title_kk': 'Текст'}}
                translation = {'title': '参考译文', 'objects': {}}
                html = review_pages(data, {}, translation, None)
                self.assertEqual(set(html), {'zh', expected})
                chinese = ReviewHTML(html['zh'])
                source = ReviewHTML(html[expected])
                self.assertEqual(source.lang, expected)
                self.assertEqual(chinese.sections['script'], source.sections['script'])
                self.assertEqual(json.loads(source.sections['dataset']), data)
                self.assertEqual(json.loads(chinese.sections['translations']), translation)
                self.assertEqual(json.loads(source.sections['translations']), {})
