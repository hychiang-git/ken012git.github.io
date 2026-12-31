import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

SPEC = importlib.util.spec_from_file_location(
    'scholar_sync', Path(__file__).resolve().parents[1] / 'bin/sync_scholar_publications.py')
sync = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sync)
PROFILE = 'test_profile'


def row(key, year=2026):
    return f'''<tr class="gsc_a_tr"><td class="gsc_a_t">
    <a class="gsc_a_at" href="/citations?citation_for_view={PROFILE}:{key}">Paper &amp; title {key}</a>
    <div class="gs_gray">A Author, B Writer</div>
    <div class="gs_gray">A venue <span>, {year}</span></div></td>
    <td class="gsc_a_c">999</td><td class="gsc_a_y"><span>{year}</span></td></tr>'''


def page(rows, more=False):
    disabled = '' if more else 'disabled'
    return ''.join(rows) + f'<button id="gsc_bpf_more" {disabled}>More</button>'


class Response:
    def __init__(self, html):
        self.html = html
        self.headers = self

    def get_content_charset(self):
        return 'iso-8859-1'

    def read(self):
        return self.html.encode('iso-8859-1')

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


class ScholarSyncTests(unittest.TestCase):
    def test_parser_keeps_only_requested_fields(self):
        parser = sync.PublicationParser()
        parser.feed(page([row('one')]))
        self.assertEqual(parser.publications, [{
            'title': 'Paper & title one', 'authors': 'A Author, B Writer', 'year': 2026,
            'url': f'https://scholar.google.com/citations?citation_for_view={PROFILE}:one'}])
        self.assertFalse(parser.has_more)

    def test_pagination_uses_actual_row_count_and_deduplicates(self):
        pages = [Response(page([row('one', 2025), row('two')], more=True)),
                 Response(page([row('two'), row('three')]))]
        with patch.object(sync, 'urlopen', side_effect=pages) as fetch:
            papers = sync.fetch_publications(PROFILE)
        self.assertEqual(len(papers), 3)
        self.assertIn('cstart=2', fetch.call_args_list[1].args[0].full_url)
        self.assertEqual([p['year'] for p in papers], [2026, 2026, 2025])

    def test_incomplete_html_is_rejected(self):
        with patch.object(sync, 'urlopen', return_value=Response(row('one'))):
            with self.assertRaisesRegex(ValueError, 'controls are missing'):
                sync.fetch_publications(PROFILE)

    def test_challenge_page_is_rejected(self):
        with patch.object(sync, 'urlopen', return_value=Response('<h1>Verify you are human</h1>')):
            with self.assertRaisesRegex(ValueError, 'no publications'):
                sync.fetch_publications(PROFILE)

    def test_other_profile_is_rejected(self):
        with patch.object(sync, 'urlopen', return_value=Response(page([row('one')]))):
            with self.assertRaisesRegex(ValueError, 'different Scholar profile'):
                sync.fetch_publications('someone_else')

    def test_fetch_failure_retains_cache_and_missing_cache_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'publications.json'
            payload = {'profile_id': PROFILE, 'publications': [{'title': 'Saved', 'url': 'https://scholar.google.com'}]}
            original = json.dumps(payload)
            output.write_text(original)
            args = ['sync', '--profile-id', PROFILE, '--output', str(output)]
            with patch.object(sys, 'argv', args), patch.object(sync, 'fetch_publications', side_effect=HTTPError('https://scholar.google.com', 403, 'Forbidden', {}, None)):
                self.assertEqual(sync.main(), 0)
                self.assertEqual(output.read_text(), original)
                output.unlink()
                self.assertEqual(sync.main(), 1)


if __name__ == '__main__':
    unittest.main()
