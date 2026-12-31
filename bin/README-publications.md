# Publications

The Publications tab renders `_data/scholar_publications.json`. Its entries contain only the title, authors as displayed by Google Scholar, year, and Scholar citation URL. The profile comes from `scholar_userid` in `_config.yml`.

Refresh the saved list locally:

```sh
python3 bin/sync_scholar_publications.py
```

The deployment workflow refreshes the list on every build and daily at 09:23 UTC. It restores the last saved Actions cache in the runner's temporary directory before fetching. If Google Scholar is unavailable, returns a challenge, or produces an incomplete paginated fetch, the saved list is retained. A build without any valid saved list fails rather than publishing an empty page. The committed JSON seeds a new cache. The refreshed JSON is committed only inside the build runner to satisfy the deployment script's clean-tree requirement; the source branch is not pushed.

The homepage's **Selected publications** remain curated through `selected={true}` in `_bibliography/papers.bib`; they keep their images and paper/code/project links. Scholar's authors may be abbreviated or truncated exactly as on the profile. No venue, citation-count, badge, or image data is stored for the full list.

To hide an entry from the website, add its full `citation_for_view` ID to
`_data/publication_exclusions.yml`. The page filters exclusions before grouping
by year, so empty year headings disappear. The Scholar snapshot stays intact;
scheduled refreshes preserve these display exclusions.
