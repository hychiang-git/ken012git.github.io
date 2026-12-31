---
layout: page
permalink: /publications/
title: Publications
description: Publications from Google Scholar, newest first.
nav: true
nav_order: 1
---

<div class="scholar-publications">
  {% assign publication_years = site.data.scholar_publications.publications | group_by: "year" %}
  {% for year in publication_years %}
    <h2>{% if year.name == "0" %}Undated{% else %}{{ year.name }}{% endif %}</h2>
    <ul>
      {% for paper in year.items %}
        <li>
          <a href="{{ paper.url | escape }}">{{ paper.title | escape }}</a>
          <div>{{ paper.authors | escape }}</div>
        </li>
      {% endfor %}
    </ul>
  {% endfor %}
  <p><a href="{{ site.data.scholar_publications.profile_url | escape }}">Google Scholar</a></p>
</div>
