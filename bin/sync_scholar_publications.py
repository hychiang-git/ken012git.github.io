#!/usr/bin/env python3
"""Refresh the Scholar publication list; retain the cache on fetch failures."""
import argparse
from datetime import datetime, timezone
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs, urlencode, urljoin, urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SCHOLAR = 'https://scholar.google.com'


class PublicationParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.publications = []
        self.row = None
        self.capture = None
        self.authors_seen = False
        self.in_year = False
        self.has_more = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get('class', '').split()
        if tag == 'button' and attrs.get('id') == 'gsc_bpf_more':
            self.has_more = 'disabled' not in attrs
        if tag == 'tr' and 'gsc_a_tr' in classes:
            self.row = {'title': '', 'authors': '', 'year': 0, 'url': ''}
            self.authors_seen = False
        if self.row is None:
            return
        if tag == 'a' and 'gsc_a_at' in classes:
            self.row['url'] = urljoin(SCHOLAR, attrs.get('href', ''))
            self.capture = 'title'
        elif tag == 'div' and 'gs_gray' in classes and not self.authors_seen:
            self.capture = 'authors'
            self.authors_seen = True
        elif tag == 'td' and 'gsc_a_y' in classes:
            self.in_year = True

    def handle_data(self, text):
        if self.row is None:
            return
        if self.capture:
            self.row[self.capture] += text
        if self.in_year:
            match = re.search(r'\b(?:19|20)\d{2}\b', text)
            if match:
                self.row['year'] = int(match[0])

    def handle_endtag(self, tag):
        if tag == 'a' and self.capture == 'title':
            self.capture = None
        elif tag == 'div' and self.capture == 'authors':
            self.capture = None
        elif tag == 'td':
            self.in_year = False
        elif tag == 'tr' and self.row is not None:
            for field in ['title', 'authors']:
                self.row[field] = ' '.join(self.row[field].split())
            if self.row['title'] and self.row['url']:
                self.publications.append(self.row)
            self.row = None
            self.capture = None


def configured_profile():
    match = re.search(r'^scholar_userid:\s*([\w-]+)',
                      (ROOT / '_config.yml').read_text(), re.MULTILINE)
    if not match:
        raise ValueError('scholar_userid is missing from _config.yml')
    return match[1]


def fetch_publications(profile_id):
    publications, seen = [], set()
    start = 0
    for _ in range(20):
        query = urlencode({'user': profile_id, 'hl': 'en', 'sortby': 'pubdate',
                           'cstart': start, 'pagesize': 100})
        request = Request(f'{SCHOLAR}/citations?{query}', headers={
            'User-Agent': 'Mozilla/5.0 (compatible; publication-list-sync/1.0)'})
        with urlopen(request, timeout=25) as response:
            html = response.read().decode(response.headers.get_content_charset() or 'utf-8')
        parser = PublicationParser()
        parser.feed(html)
        if not parser.publications:
            raise ValueError('Scholar returned no publications')
        added = 0
        for paper in parser.publications:
            citation = parse_qs(urlparse(paper['url']).query).get('citation_for_view', [''])[0]
            if not citation.startswith(profile_id + ':'):
                raise ValueError('A publication belongs to a different Scholar profile')
            if citation not in seen:
                seen.add(citation)
                publications.append(paper)
                added += 1
        if parser.has_more is None:
            raise ValueError('Scholar pagination controls are missing')
        if not parser.has_more:
            return sorted(publications, key=lambda p: p['year'], reverse=True)
        if not added:
            raise ValueError('Scholar pagination repeated a page')
        start += len(parser.publications)
    raise ValueError('Scholar pagination exceeded its limit')


def valid_cache(path, profile_id):
    try:
        data = json.loads(path.read_text())
        papers = data['publications']
        return (data['profile_id'] == profile_id and isinstance(papers, list)
                and bool(papers) and all(p.get('title') and p.get('url') for p in papers))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile-id')
    parser.add_argument('--output', type=Path, default=ROOT / '_data/scholar_publications.json')
    args = parser.parse_args()
    profile_id = args.profile_id or configured_profile()
    try:
        publications = fetch_publications(profile_id)
        data = {'profile_id': profile_id,
                'profile_url': f'{SCHOLAR}/citations?user={profile_id}&hl=en',
                'updated_at': datetime.now(timezone.utc).isoformat(),
                'publications': publications}
        args.output.parent.mkdir(parents=True, exist_ok=True)
        temporary = args.output.with_suffix(args.output.suffix + '.tmp')
        temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
        temporary.replace(args.output)
    except (OSError, ValueError) as error:
        if valid_cache(args.output, profile_id):
            print(f'Scholar refresh unavailable ({error}); using saved publications.', file=sys.stderr)
            return 0
        print(f'Cannot refresh publications and no valid cache exists: {error}', file=sys.stderr)
        return 1
    print(f'Refreshed {len(publications)} Google Scholar publications.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
