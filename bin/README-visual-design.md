# Website visual system

Direction: a minimal research website with readable, Confluence-like long-form pages.

Informed by UI UX Pro Max's Minimalism & Swiss Style, readable-text, image-layout,
keyboard-focus, and contrast guidance (upstream commit c5bf3c9, reviewed 2026-12-30):
https://github.com/nextlevelbuilder/ui-ux-pro-max-skill

The repository's recommendations are adapted to this Jekyll/Bootstrap/Sass site.
No new UI framework or animation library is required.

- Use the existing locally hosted Inter variable font, weight 400 for body copy,
  500 for controls, and 600 for headings. Preserve math/code fonts.
- Keep long-form articles at their existing 47.5rem width. Homepage width follows
  `max_width` in `_config.yml`; headings and sections share a spacing scale.
- Use a lightly tinted canvas with static mint/blue radial washes. Keep diagrams
  and logos on their original white surfaces; avoid animated backgrounds.
- Use `--global-*` semantic colors for both themes. `_sass/_site.scss` owns the
  shared visual rules; `_sass/_navigation.scss` owns navigation/social/footer.
- Use content-driven grids for publications, work, and education. Images preserve
  their aspect ratios; organization logos sit on white for original brand colors.
- Lay out project cards in an equal-height CSS Grid (three/two/one columns).
  Preserve full descriptions and contain figures in consistent media slots.
- Keep links clear, focus visible, and navigation and mobile publication controls
  at least 44 CSS pixels tall. Never hide essential text with fixed row heights.
- Retain the static Hibana poster for reduced motion. Disclosure controls use
  native buttons with expanded state and work with Enter or Space.

Homepage experience and education content live in `_data/experience.yml` and
`_data/education.yml`; the shared include is `_includes/experience_list.html`.
Selected publications still come from BibTeX; the full list still comes from the
Google Scholar snapshot and sync workflow.

Review at 375, 768, 1024, and 1440px, in light/dark modes, with keyboard navigation,
reduced motion, and enlarged text. This refactor changes presentation; deployment
and Scholar-refresh behavior remain unchanged.
