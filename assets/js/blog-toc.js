(() => {
  document.querySelectorAll('.blog-post.has-toc').forEach((post) => {
    const toc = post.querySelector('.post-toc');
    const list = toc?.querySelector('.post-toc-list');
    const headings = Array.from(post.querySelectorAll('.post-content h2[id], .post-content h3[id]'));
    if (!toc || !list || !headings.length || list.children.length) return;

    let section = null;
    const entries = headings.map((heading) => {
      const item = document.createElement('li');
      const link = document.createElement('a');
      link.href = '#' + encodeURIComponent(heading.id);
      link.textContent = heading.dataset.tocTitle || heading.textContent.trim();

      if (heading.tagName === 'H2' || !section) {
        const row = document.createElement('div');
        row.className = 'post-toc-row';
        row.appendChild(link);
        item.appendChild(row);
        list.appendChild(item);
        section = { link, row, id: heading.id, sublist: null };
      } else {
        if (!section.sublist) {
          const group = section;
          group.sublist = document.createElement('ol');
          group.sublist.className = 'post-toc-subsections';
          group.sublist.id = 'toc-' + group.id;
          group.sublist.hidden = true;
          group.row.parentElement.appendChild(group.sublist);
          const toggle = document.createElement('button');
          toggle.type = 'button';
          toggle.className = 'post-toc-toggle';
          const svgNS = 'http://www.w3.org/2000/svg';
          const chevron = document.createElementNS(svgNS, 'svg');
          chevron.setAttribute('viewBox', '0 0 16 16');
          chevron.setAttribute('width', '14');
          chevron.setAttribute('height', '14');
          chevron.setAttribute('aria-hidden', 'true');
          chevron.setAttribute('focusable', 'false');
          const path = document.createElementNS(svgNS, 'path');
          path.setAttribute('d', 'M6 3.5 10.5 8 6 12.5');
          path.setAttribute('fill', 'none');
          path.setAttribute('stroke', 'currentColor');
          path.setAttribute('stroke-width', '1.5');
          path.setAttribute('stroke-linecap', 'round');
          path.setAttribute('stroke-linejoin', 'round');
          chevron.appendChild(path);
          toggle.appendChild(chevron);
          toggle.setAttribute('aria-expanded', 'false');
          toggle.setAttribute('aria-controls', group.sublist.id);
          toggle.setAttribute('aria-label', 'Show subsections for ' + group.link.textContent);
          toggle.addEventListener('click', () => {
            const expanded = group.sublist.hidden;
            group.sublist.hidden = !expanded;
            toggle.setAttribute('aria-expanded', String(expanded));
            toggle.setAttribute('aria-label', (expanded ? 'Hide' : 'Show') + ' subsections for ' + group.link.textContent);
            scheduleUpdate();
          });
          group.row.appendChild(toggle);
        }
        item.className = 'post-toc-subsection';
        item.appendChild(link);
        section.sublist.appendChild(item);
      }
      return { link, section };
    });

    const wideScreen = window.matchMedia('(min-width: 1280px)');
    toc.open = wideScreen.matches;
    wideScreen.addEventListener('change', (event) => { toc.open = event.matches; });
    toc.hidden = false;

    let scheduled = false;
    const updateCurrentHeading = () => {
      scheduled = false;
      let current = 0;
      headings.forEach((heading, index) => {
        if (heading.getBoundingClientRect().top <= 120) current = index;
      });
      const entry = entries[current];
      const activeLink = entry.section.sublist?.hidden ? entry.section.link : entry.link;
      entries.forEach(({ link }) => {
        if (link === activeLink) link.setAttribute('aria-current', 'location');
        else link.removeAttribute('aria-current');
      });
    };
    const scheduleUpdate = () => {
      if (scheduled) return;
      scheduled = true;
      window.requestAnimationFrame(updateCurrentHeading);
    };
    window.addEventListener('scroll', scheduleUpdate, { passive: true });
    window.addEventListener('resize', scheduleUpdate);
    window.addEventListener('hashchange', scheduleUpdate);
    window.addEventListener('load', scheduleUpdate, { once: true });
    updateCurrentHeading();
  });
})();
