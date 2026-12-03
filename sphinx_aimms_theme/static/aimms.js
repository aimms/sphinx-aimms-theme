/* aimms help page tools: page tools row, "Copy page as Markdown", "Used on this page".
   Plain JavaScript, no dependencies. Everything here is an enhancement: the page reads fine without it. */
(function () {
    'use strict';

    function ready(fn) {
        if (document.readyState !== 'loading') { fn(); } else { document.addEventListener('DOMContentLoaded', fn); }
    }

    function articleBody() {
        return document.querySelector('[itemprop="articleBody"]') || document.querySelector('.rst-content .document');
    }

    /* ---------- 1. Move the page tools row right under the page title ---------- */
    function placePageMeta() {
        var meta = document.querySelector('.aimms-page-meta');
        var body = articleBody();
        if (!meta || !body || meta.closest('.aimms-page-header')) { return; }
        var h1 = body.querySelector('h1');
        if (h1) {
            h1.parentNode.insertBefore(meta, h1.nextSibling);
        }
        meta.classList.add('aimms-page-meta-placed');
    }

    /* ---------- 2. Copy page as Markdown ---------- */
    function absolute(url) {
        try { return new URL(url, window.location.href).href; } catch (e) { return url; }
    }

    function inline(node) {
        var out = '';
        node.childNodes.forEach(function (child) {
            if (child.nodeType === 3) { out += child.textContent.replace(/\s+/g, ' '); return; }
            if (child.nodeType !== 1) { return; }
            var tag = child.tagName.toLowerCase();
            if (child.classList.contains('headerlink') || child.classList.contains('copybtn')) { return; }
            if (tag === 'code' || tag === 'tt') { out += '`' + child.textContent + '`'; return; }
            if (tag === 'strong' || tag === 'b') { out += '**' + inline(child).trim() + '**'; return; }
            if (tag === 'em' || tag === 'i') {
                if (child.classList.contains('fa')) { out += inline(child); return; }
                out += '*' + inline(child).trim() + '*'; return;
            }
            if (tag === 'a') {
                var text = inline(child).trim();
                var href = child.getAttribute('href');
                out += href && text ? '[' + text + '](' + absolute(href) + ')' : text;
                return;
            }
            if (tag === 'img') { out += '![' + (child.getAttribute('alt') || '') + '](' + absolute(child.getAttribute('src')) + ')'; return; }
            if (tag === 'br') { out += '\n'; return; }
            out += inline(child);
        });
        return out;
    }

    function block(node, depth) {
        var out = [];
        node.childNodes.forEach(function (child) {
            if (child.nodeType === 3) {
                var t = child.textContent.trim();
                if (t) { out.push(t); }
                return;
            }
            if (child.nodeType !== 1) { return; }
            var tag = child.tagName.toLowerCase();
            var cls = child.classList;
            if (cls.contains('aimms-page-meta') || cls.contains('copybtn') || cls.contains('headerlink') ||
                tag === 'script' || tag === 'style' || tag === 'button') { return; }
            var h = /^h([1-6])$/.exec(tag);
            if (h) { out.push(new Array(+h[1] + 1).join('#') + ' ' + inline(child).trim()); return; }
            if (tag === 'p') { out.push(inline(child).trim()); return; }
            if (tag === 'pre') {
                var lang = '';
                var wrapper = child.closest('[class*="highlight-"]');
                if (wrapper) {
                    var m = /highlight-([\w-]+)/.exec(wrapper.className);
                    if (m && m[1] !== 'default' && m[1] !== 'none') { lang = m[1]; }
                }
                var clone = child.cloneNode(true);
                clone.querySelectorAll('.linenos, .gp').forEach(function (n) { n.remove(); });
                out.push('```' + lang + '\n' + clone.textContent.replace(/\n$/, '') + '\n```');
                return;
            }
            if (tag === 'ul' || tag === 'ol') {
                var i = 0;
                var items = [];
                child.querySelectorAll(':scope > li').forEach(function (li) {
                    i += 1;
                    var marker = tag === 'ol' ? i + '. ' : '- ';
                    var text = block(li, depth + 1).replace(/\n/g, '\n  ');
                    items.push(new Array(depth + 1).join('  ') + marker + text);
                });
                out.push(items.join('\n'));
                return;
            }
            if (tag === 'table') {
                var rows = [];
                child.querySelectorAll('tr').forEach(function (tr, r) {
                    var cells = [];
                    tr.querySelectorAll('th, td').forEach(function (c) { cells.push(inline(c).trim().replace(/\|/g, '\\|')); });
                    rows.push('| ' + cells.join(' | ') + ' |');
                    if (r === 0) { rows.push('|' + cells.map(function () { return ' --- '; }).join('|') + '|'); }
                });
                out.push(rows.join('\n'));
                return;
            }
            if (cls.contains('admonition') || cls.contains('topic') || cls.contains('sidebar')) {
                var inner = block(child, depth).split('\n').map(function (l) { return '> ' + l; }).join('\n');
                out.push(inner);
                return;
            }
            if (cls.contains('admonition-title') || cls.contains('topic-title') || cls.contains('sidebar-title')) {
                out.push('**' + inline(child).trim() + '**');
                return;
            }
            if (tag === 'img') { out.push('![' + (child.getAttribute('alt') || '') + '](' + absolute(child.getAttribute('src')) + ')'); return; }
            if (tag === 'dl') {
                child.querySelectorAll(':scope > dt').forEach(function (dt) {
                    out.push('**' + inline(dt).trim() + '**');
                    var dd = dt.nextElementSibling;
                    if (dd && dd.tagName.toLowerCase() === 'dd') { out.push(block(dd, depth)); }
                });
                return;
            }
            out.push(block(child, depth));
        });
        return out.filter(function (s) { return s && s.trim(); }).join('\n\n');
    }

    function pageAsMarkdown() {
        var body = articleBody();
        if (!body) { return ''; }
        return block(body, 0).replace(/\n{3,}/g, '\n\n').trim() + '\n\nSource: ' + window.location.href.split('#')[0] + '\n';
    }

    function setupCopyMarkdown() {
        document.querySelectorAll('.aimms-copy-markdown').forEach(function (button) {
            var label = button.textContent;
            button.addEventListener('click', function () {
                if (!navigator.clipboard) { return; }
                navigator.clipboard.writeText(pageAsMarkdown()).then(function () {
                    button.textContent = 'Copied';
                    button.classList.add('copied');
                    setTimeout(function () { button.textContent = label; button.classList.remove('copied'); }, 1600);
                });
            });
        });
    }

    /* ---------- 3. Used on this page: aimms functions and references linked from the text ---------- */
    function setupUsedOnPage() {
        var box = document.querySelector('.aimms-used-on-page');
        var body = articleBody();
        if (!box || !body) { return; }
        var list = box.querySelector('ul');
        var seen = {};
        var count = 0;
        body.querySelectorAll('a.reference > code.xref').forEach(function (code) {
            var link = code.parentNode;
            var href = link.getAttribute('href') || '';
            // only aimms objects (aimms domain roles, :any:, links to the other aimms sites); not downloads or page links
            var isAimms = code.classList.contains('aimms') || code.classList.contains('any') || link.classList.contains('external');
            if (!isAimms || code.classList.contains('download') || code.classList.contains('std-ref') || code.classList.contains('std-doc')) { return; }
            if (!href || href.charAt(0) === '#' || seen[href]) { return; }
            seen[href] = true;
            count += 1;
            if (count > 12) { return; }
            var li = document.createElement('li');
            var a = document.createElement('a');
            a.href = href;
            a.textContent = code.textContent.trim();
            if (link.title) { a.title = link.title; }
            li.appendChild(a);
            list.appendChild(li);
        });
        if (count > 0) { box.hidden = false; }
    }


    /* ---------- Right column cards: Downloads and Related pages ---------- */
    var FILE_RE = /\.(zip|aimmspack|aimms|ams|aimmsproj|xlsx|xlsm|xls|csv|json|xml|pdf|py|txt|dll|gms|lp|mps)(\?|#|$)/i;

    function sideCard(cls, title, items) {
        var box = document.createElement('div');
        box.className = 'aimms-side-card ' + cls;
        var t = document.createElement('div');
        t.className = 'aimms-side-card-title';
        t.textContent = title;
        box.appendChild(t);
        var ul = document.createElement('ul');
        items.forEach(function (it) {
            var li = document.createElement('li');
            var a = document.createElement('a');
            a.href = it.href;
            if (it.icon) {
                var i = document.createElement('span');
                i.className = 'fa ' + it.icon;
                i.setAttribute('aria-hidden', 'true');
                a.appendChild(i);
            }
            var label = document.createElement('span');
            label.className = 'aimms-side-card-label';
            label.textContent = it.text;
            a.appendChild(label);
            if (it.meta) {
                var m = document.createElement('span');
                m.className = 'aimms-side-card-meta';
                m.textContent = it.meta;
                a.appendChild(m);
            }
            if (it.download) { a.setAttribute('download', ''); }
            li.appendChild(a);
            ul.appendChild(li);
        });
        box.appendChild(ul);
        return box;
    }

    function fileName(href) {
        var path = href.split(/[?#]/)[0];
        return decodeURIComponent(path.substring(path.lastIndexOf('/') + 1));
    }

    function setupDownloads() {
        var toc = document.querySelector('.localtoc');
        var body = articleBody();
        if (!toc || !body || document.body.classList.contains('aimms-is-home')) { return; }
        var seen = {};
        var items = [];
        function add(a, text) {
            var href = a.href;
            if (!href || seen[href]) { return; }
            seen[href] = true;
            var name = fileName(href);
            var ext = (FILE_RE.exec(name) || [, ''])[1].toUpperCase();
            items.push({ href: href, text: text || name, meta: ext, icon: 'fa-download', download: a.classList.contains('download') });
        }
        // the zip buttons the header made from the badges first
        document.querySelectorAll('.aimms-page-header a.aimms-badge-link').forEach(function (a) {
            if (/\.zip($|\?)/i.test(a.href)) { add(a, fileName(a.href)); }
        });
        body.querySelectorAll('a[href]').forEach(function (a) {
            if (a.closest('.toctree-wrapper')) { return; }
            var isDownload = a.classList.contains('download') || a.querySelector('code.download');
            if (isDownload || FILE_RE.test(a.getAttribute('href') || '')) {
                if (/^(https?:)?\/\/(www\.)?(youtube|youtu\.be|vimeo)/i.test(a.href)) { return; }
                // an embedded PDF (.. aimms-pdf::): list it once, by its title, not by its button text
                var pdf = a.closest('.aimms-pdf');
                add(a, pdf ? (pdf.getAttribute('data-title') || fileName(a.href)) : ((a.textContent || '').trim() || fileName(a.href)));
            }
        });
        if (!items.length) { return; }
        insertCard(toc, sideCard('aimms-downloads', 'Downloads', items.slice(0, 6)));
    }

    function setupRelated() {
        var toc = document.querySelector('.localtoc');
        var body = articleBody();
        if (!toc || !body || document.body.classList.contains('aimms-is-home')) { return; }
        var here = location.href.split('#')[0];
        var seen = {};
        seen[here] = true;
        var items = [];
        body.querySelectorAll('a.reference').forEach(function (a) {
            if (items.length >= 6) { return; }
            if (a.closest('.toctree-wrapper, .aimms-page-header, .aimms-home-extras')) { return; }
            var code = a.querySelector('code');
            if (code && !code.classList.contains('std-doc') && !code.classList.contains('std-ref')) { return; }
            var raw = a.getAttribute('href') || '';
            if (!raw || raw.charAt(0) === '#' || FILE_RE.test(raw)) { return; }
            var internal = a.classList.contains('internal');
            var aimmsSite = /^https?:\/\/[^/]*aimms\.com\//i.test(a.href) && !/community\.aimms\.com\/(ideas|$)/i.test(a.href);
            if (!internal && !aimmsSite) { return; }
            var page = a.href.split('#')[0];
            if (seen[page]) { return; }
            var text = (a.textContent || '').replace(/\s+/g, ' ').trim();
            if (!text || text.length < 3 || /^(here|this|link|this page|this article)$/i.test(text)) { return; }
            seen[page] = true;
            items.push({ href: a.href, text: text, icon: internal ? '' : 'fa-external-link' });
        });
        if (!items.length) { return; }
        insertCard(toc, sideCard('aimms-related', 'Related pages', items));
    }

    // order in the right column: On this page, Downloads, Used on this page, Related pages, More in
    function insertCard(toc, card) {
        var order = ['aimms-downloads', 'aimms-used-on-page', 'aimms-related', 'aimms-more-in'];
        var rank = function (el) {
            for (var i = 0; i < order.length; i++) { if (el.classList && el.classList.contains(order[i])) { return i; } }
            return -1;
        };
        var mine = rank(card);
        var next = null;
        Array.prototype.some.call(toc.children, function (el) {
            if (rank(el) > mine) { next = el; return true; }
            return false;
        });
        toc.insertBefore(card, next);
        toc.style.display = '';
    }

    // the right column is rendered for every page; drop it when it has nothing to show
    function hideEmptyLocalToc() {
        var toc = document.querySelector('.localtoc');
        if (!toc) { return; }
        var box = toc.querySelector('.aimms-used-on-page');
        var hasUsed = box && !box.hidden;
        if (!toc.querySelector(':scope > ul li a') && !hasUsed && !toc.querySelector('.aimms-more-in, .aimms-side-card')) {
            toc.style.display = 'none';
            toc.classList.add('aimms-toc-empty');
            var doc = document.querySelector('.document');
            if (doc) { doc.classList.remove('document-toc'); }
        }
    }

    /* ---------- Page header: breadcrumbs, title and page tools in one blue band ---------- */
    function buildPageHeader() {
        var nav = document.querySelector('[data-aimms-page-header]');
        var body = articleBody();
        if (!nav || !body) { return; }
        var built = nav.querySelector('.aimms-page-header');
        if (built) { finishServerHeader(built, body); return; }
        var crumbs = nav.querySelector('.wy-breadcrumbs');
        var h1 = body.querySelector('h1');
        if (!h1) { return; }
        var header = document.createElement('header');
        header.className = 'aimms-page-header';
        // a single crumb only repeats the title (home pages)
        var isHome = !crumbs || crumbs.children.length <= 1;
        if (!isHome) { header.appendChild(crumbs); } else if (crumbs) { crumbs.style.display = 'none'; }
        header.appendChild(h1);
        if (isHome) {
            buildHomeHeader(header, body);
        }

        // one line on what the page is about: the page's own meta description
        var desc = document.querySelector('meta[name="description"]');
        if (!isHome && desc && desc.content && desc.content.trim()) {
            var lede = document.createElement('p');
            lede.className = 'aimms-page-lede';
            lede.textContent = desc.content.trim();
            header.appendChild(lede);
        }

        var badges = collectBadges(body);
        if (badges.facts.length) {
            var facts = document.createElement('div');
            facts.className = 'aimms-page-facts';
            badges.facts.forEach(function (f) { facts.appendChild(f); });
            header.appendChild(facts);
        }

        var meta = document.querySelector('.aimms-page-meta');
        if (meta) {
            if (badges.links.length) {
                meta.classList.add('aimms-has-downloads');
                for (var i = badges.links.length - 1; i >= 0; i--) {
                    meta.insertBefore(badges.links[i], meta.firstChild);
                }
            }
            header.appendChild(meta);
        }
        nav.parentNode.insertBefore(header, nav);
        document.body.classList.add('aimms-has-page-header');
        // help band at the end of every page
        var band = document.querySelector('.aimms-home-extras .aimms-help-band');
        if (band) { body.appendChild(band); }
        alignLocalToc(header);
        window.addEventListener('resize', function () { alignLocalToc(header); });
    }


    /* ---------- Home page: header with search and building blocks, help band, recent articles ---------- */
    // the four-block cluster of the brand (two on top, one in the middle, one bottom left),
    // joined with the logo connection: square corners at each touch point, concave fillets beside it
    function blockCluster(size) {
        var s = size / 3, r = 0.11 * s, k = 1.8 * r;
        function block(x, y, sq) {
            var c = function (n) { return sq.indexOf(n) >= 0 ? 0 : r; };
            var tl = c('tl'), tr = c('tr'), br = c('br'), bl = c('bl');
            return 'M' + (x + tl) + ',' + y + ' H' + (x + s - tr) + ' Q' + (x + s) + ',' + y + ' ' + (x + s) + ',' + (y + tr) +
                ' V' + (y + s - br) + ' Q' + (x + s) + ',' + (y + s) + ' ' + (x + s - br) + ',' + (y + s) +
                ' H' + (x + bl) + ' Q' + x + ',' + (y + s) + ' ' + x + ',' + (y + s - bl) +
                ' V' + (y + tl) + ' Q' + x + ',' + y + ' ' + (x + tl) + ',' + y + ' Z';
        }
        function fillet(px, py, dx, dy) {
            return 'M' + px + ',' + (py + dy * k) + ' Q' + px + ',' + py + ' ' + (px + dx * k) + ',' + py + ' L' + px + ',' + py + ' Z';
        }
        var d = [block(0, 0, ['br']), block(2 * s, 0, ['bl']), block(s, s, ['tl', 'tr', 'bl']), block(0, 2 * s, ['tr']),
            fillet(s, s, 1, -1), fillet(s, s, -1, 1), fillet(2 * s, s, -1, -1), fillet(2 * s, s, 1, 1),
            fillet(s, 2 * s, 1, 1), fillet(s, 2 * s, -1, -1)].join(' ');
        var ns = 'http://www.w3.org/2000/svg';
        var svg = document.createElementNS(ns, 'svg');
        svg.setAttribute('class', 'aimms-home-blocks');
        svg.setAttribute('viewBox', '0 0 ' + size + ' ' + size);
        svg.setAttribute('aria-hidden', 'true');
        var path = document.createElementNS(ns, 'path');
        path.setAttribute('d', d);
        svg.appendChild(path);
        return svg;
    }

    function buildHomeHeader(header, body) {
        header.classList.add('aimms-page-header-home');
        document.body.classList.add('aimms-is-home');
        // one-liner: a subtitle written under the home title, else the page's meta description
        var sub = body.querySelector('.home_header:not(h1)');
        var text = '';
        if (sub && !sub.querySelector('img')) {
            text = sub.textContent.trim();
            sub.parentNode.removeChild(sub);
        } else {
            var desc = document.querySelector('meta[name="description"]');
            text = desc && desc.content ? desc.content.trim() : '';
        }
        if (text) {
            var lede = document.createElement('p');
            lede.className = 'aimms-page-lede';
            lede.textContent = text;
            header.appendChild(lede);
        }
        var extras = document.querySelector('.aimms-home-extras');
        if (extras) {
            var search = extras.querySelector('.aimms-home-search');
            var sugg = extras.querySelector('.aimms-home-suggestions');
            if (search) { header.appendChild(search); }
            if (sugg) { header.appendChild(sugg); }
        }
        header.appendChild(blockCluster(480));
        // Recently added lists are built by the aimms-recent directive
    }

    // "Recently added" lists: add each article's one-liner (its meta description)
    function fillRecent(body) {
        var links = body.querySelectorAll('.aimms-home-recent li a.reference.internal');
        if (!links.length || !window.fetch || location.protocol === 'file:') { return; }
        Array.prototype.forEach.call(links, function (a) {
            fetch(a.href).then(function (r) { return r.ok ? r.text() : ''; }).then(function (html) {
                var m = /<meta[^>]+name="description"[^>]*>/i.exec(html) || [];
                var c = m[0] ? /content="([^"]*)"/i.exec(m[0]) : null;
                if (!c) { return; }
                var t = document.createElement('textarea');
                t.innerHTML = c[1];
                var span = document.createElement('span');
                span.className = 'aimms-home-recent-desc';
                span.textContent = t.value;
                a.parentNode.appendChild(span);
            }).catch(function () {});
        });
    }


    /* ---------- "More in <section>": the pages next to this one in the menu, under On this page ---------- */
    function setupMoreIn() {
        var toc = document.querySelector('.localtoc');
        var current = document.querySelector('.wy-menu-vertical a.current');
        if (!toc || !current || document.body.classList.contains('aimms-is-home')) { return; }
        var li = current.closest('li');
        var list = li && li.parentNode;
        var parentLi = list && list.closest('li');
        var parentLink = parentLi ? parentLi.querySelector(':scope > a') : null;
        if (!list || !parentLink) { return; }
        var items = [];
        Array.prototype.forEach.call(list.children, function (sib) {
            var a = sib.querySelector(':scope > a');
            if (a && sib !== li) { items.push(a); }
        });
        if (!items.length) { return; }
        // the pages right after this one first, then the ones before it
        var pos = Array.prototype.indexOf.call(list.children, li);
        var related = {};
        toc.querySelectorAll('.aimms-related a').forEach(function (a) { related[a.href.split('#')[0]] = true; });
        items = items.filter(function (a) { return !related[a.href.split('#')[0]]; });
        if (!items.length) { return; }
        items.sort(function (a, b) {
            var ia = Array.prototype.indexOf.call(list.children, a.parentNode);
            var ib = Array.prototype.indexOf.call(list.children, b.parentNode);
            return ((ia - pos + 1000) % 1000) - ((ib - pos + 1000) % 1000);
        });
        var box = document.createElement('div');
        box.className = 'aimms-more-in';
        var title = document.createElement('div');
        title.className = 'aimms-more-in-title';
        title.textContent = 'More in ';
        var up = document.createElement('a');
        up.href = parentLink.href;
        up.textContent = parentLink.textContent.trim();
        title.appendChild(up);
        box.appendChild(title);
        var ul = document.createElement('ul');
        items.slice(0, 5).forEach(function (a) {
            var item = document.createElement('li');
            var link = document.createElement('a');
            link.href = a.href;
            link.textContent = a.textContent.trim();
            item.appendChild(link);
            ul.appendChild(item);
        });
        box.appendChild(ul);
        insertCard(toc, box);
    }


    // the header was rendered by the template (page.py): only add the badges and the help band
    function finishServerHeader(header, body) {
        var badges = collectBadges(body);
        var meta = header.querySelector('.aimms-page-meta');
        if (badges.facts.length) {
            var facts = document.createElement('div');
            facts.className = 'aimms-page-facts';
            badges.facts.forEach(function (f) { facts.appendChild(f); });
            header.insertBefore(facts, meta);
        }
        if (meta && badges.links.length) {
            meta.classList.add('aimms-has-downloads');
            for (var i = badges.links.length - 1; i >= 0; i--) { meta.insertBefore(badges.links[i], meta.firstChild); }
        }
        var band = document.querySelector('.aimms-home-extras .aimms-help-band');
        if (band) { body.appendChild(band); }
        alignLocalToc(header);
        window.addEventListener('resize', function () { alignLocalToc(header); });
    }

    /* ---------- Right column follows the page, and stops above the footer ---------- */
    function stickyLocalToc() {
        var toc = document.querySelector('.localtoc');
        if (!toc || getComputedStyle(toc).display === 'none') { return; }
        var gap = 24, ticking = false;
        function topbar() { var t = document.querySelector('.aimms-topbar'); return t ? t.getBoundingClientRect().bottom : 0; }
        function update() {
            ticking = false;
            toc.style.transform = '';
            var r = toc.getBoundingClientRect();
            var start = topbar() + 48;
            var shift = r.top < start ? start - r.top : 0;
            var foot = document.querySelector('footer');
            if (foot) {
                var limit = foot.getBoundingClientRect().top - gap;
                if (r.bottom + shift > limit) { shift = Math.max(0, limit - r.bottom); }
            }
            if (shift) { toc.style.transform = 'translateY(' + shift + 'px)'; }
        }
        function onScroll() { if (!ticking) { ticking = true; requestAnimationFrame(update); } }
        window.addEventListener('scroll', onScroll, { passive: true });
        window.addEventListener('resize', onScroll);
        update();
    }

    /* shields.io badges ("Zip", "Repository", "AIMMS 25.9") become brand chips and buttons */
    function parseBadge(src) {
        var m = /img\.shields\.io\/badge\/([^?#]+)/.exec(src);
        if (!m) { return null; }
        var raw = decodeURIComponent(m[1]).replace(/--/g, '\u0000').replace(/__/g, '\u0001');
        var parts = raw.split('-').map(function (p) {
            return p.replace(/\u0000/g, '-').replace(/_/g, ' ').replace(/\u0001/g, '_').trim();
        });
        if (parts.length >= 3) { return { label: parts[0], message: parts[1] }; }
        return { label: '', message: parts[0] };
    }

    function collectBadges(body) {
        var out = { facts: [], links: [] };
        var imgs = body.querySelectorAll('img[src*="img.shields.io/badge/"]');
        Array.prototype.forEach.call(imgs, function (img) {
            var b = parseBadge(img.getAttribute('src'));
            if (!b) { return; }
            var link = img.closest('a');
            var holder = link || img;
            if (link) {
                var a = document.createElement('a');
                a.href = link.href;
                a.className = 'aimms-outline-button aimms-badge-link';
                var isZip = /\.zip($|\?)/i.test(link.href) || /^zip$/i.test(b.message);
                var icon = isZip ? 'fa-download' : (/github\.com/.test(link.href) ? 'fa-github' : 'fa-external-link');
                var text = isZip ? 'Download ' + (b.message.toLowerCase() === 'zip' ? '.zip' : b.message) : (b.label ? b.label + ' ' + b.message : b.message);
                a.innerHTML = '<span class="fa ' + icon + '" aria-hidden="true"></span> ';
                a.appendChild(document.createTextNode(text));
                if (isZip) { a.classList.add('aimms-badge-primary'); }
                out.links.push(a);
            } else {
                var chip = document.createElement('span');
                chip.className = 'aimms-fact';
                var yes = /^(yes|true)$/i.test(b.message);
                if (b.label) {
                    var k = document.createElement('span');
                    k.className = 'aimms-fact-label';
                    k.textContent = b.label;
                    chip.appendChild(k);
                }
                if (!yes || !b.label) { chip.appendChild(document.createTextNode(' ' + b.message)); }
                out.facts.push(chip);
            }
            var parent = holder.parentNode;
            parent.removeChild(holder);
            // drop the paragraph or line that only held badges
            if (parent && parent !== body && parent.matches && parent.matches('p') && !parent.textContent.trim() && !parent.querySelector('img')) {
                parent.parentNode.removeChild(parent);
            }
        });
        return out;
    }

    // the right column starts at the first line of text, under the header
    function alignLocalToc(header) {
        var toc = document.querySelector('.localtoc');
        if (!toc || !toc.offsetParent) { return; }
        var base = toc.offsetParent.getBoundingClientRect().top;
        var top = header.getBoundingClientRect().bottom - base + 32;
        toc.style.setProperty('--aimms-localtoc-top', top + 'px');
    }

    /* ---------- Search ----------
       Top bar: all aimms help sites, grouped per site. Home search: this site first, then
       the other sites. search_scope 'site' (SC Navigator): only this site.
       Engine: Pagefind (index built with the site) or Algolia (search_engine option).
       Settings come from window.AIMMS_SEARCH (search.py); without them the forms just go
       to the Sphinx search page. */
    function setupSearch() {
        var cfg = window.AIMMS_SEARCH;
        if (!cfg || !window.fetch || !window.Promise) { return; }
        if (cfg.engine === 'pagefind' && location.protocol === 'file:') { return; }
        document.documentElement.classList.add('aimms-live-search');
        var engine = cfg.engine === 'algolia' ? algoliaEngine(cfg) : pagefindEngine(cfg);
        ['aimms-search-input', 'aimms-home-search-input'].forEach(function (id) {
            var input = document.getElementById(id);
            if (input) { searchBox(input, cfg, engine, id === 'aimms-search-input' ? 'top' : 'home'); }
        });
        // quick searches under the home search: run them in the home search
        document.addEventListener('click', function (e) {
            var a = e.target.closest && e.target.closest('.aimms-home-suggestions a');
            var input = document.getElementById('aimms-home-search-input');
            if (!a || !input) { return; }
            e.preventDefault();
            input.value = a.textContent.trim();
            input.focus();
            input.dispatchEvent(new Event('input', { bubbles: true }));
        });
    }

    function siteOf(url, cfg) {
        var best = null;
        cfg.sites.forEach(function (s) {
            if (url.indexOf(s.url) === 0 && (!best || s.url.length > best.url.length)) { best = s; }
        });
        return best ? best.label : '';
    }

    // Pagefind: this site's index, plus the other help sites' indexes for the top bar.
    // An index that cannot be read (not published yet, or the other domain does not allow it)
    // is left out, so the search keeps working with what it can reach.
    function pagefindEngine(cfg) {
        var ready = null;
        function load() {
            if (ready) { return ready; }
            var url = new URL(cfg.bundle + 'pagefind.js', document.baseURI).href;
            var base = new URL(cfg.baseUrl, document.baseURI).pathname;
            ready = import(url).then(function (pf) {
                return pf.options({ baseUrl: base, excerptLength: 18 }).then(function () {
                    return Promise.all((cfg.merge || []).map(function (m) {
                        return fetch(m.bundle + 'pagefind-entry.json', { mode: 'cors' })
                            .then(function (r) { return r.ok ? m : null; })
                            .catch(function () { return null; });
                    }));
                }).then(function (ok) {
                    return ok.filter(Boolean).reduce(function (p, m) {
                        return p.then(function () { return pf.mergeIndex(m.bundle, { baseUrl: m.baseUrl }); })
                            .catch(function () {});
                    }, Promise.resolve());
                }).then(function () { return pf; });
            });
            return ready;
        }
        return {
            ranked: true,
            preload: load,
            search: function (q, mode) {
                return load().then(function (pf) {
                    // all sites ranked together, plus this site's best pages (first on the home
                    // search, and always present in the top bar)
                    var own = cfg.scope !== 'site'
                        ? pf.search(q, { filters: { site: cfg.siteLabel } }) : Promise.resolve({ results: [] });
                    return Promise.all([own, pf.debouncedSearch(q, {}, 100)]);
                }).then(function (res) {
                    if (!res[1]) { return null; }
                    var own = res[0].results.slice(0, mode === 'home' ? 6 : 3);
                    var all = res[1].results.slice(0, 30);
                    var list = mode === 'home' ? own.concat(all) : all.concat(own);
                    return Promise.all(list.map(function (r) { return r.data(); }));
                }).then(function (list) {
                    if (!list) { return null; }
                    return list.map(function (d) {
                        var sub = (d.sub_results || [])[0];
                        var page = (d.meta && d.meta.title) || d.url;
                        var useSub = sub && sub.title && sub.title !== page;
                        var site = (d.filters && d.filters.site && d.filters.site[0]) || siteOf(d.url, cfg) || cfg.siteLabel;
                        return {
                            url: useSub ? sub.url : d.url,
                            page: page,
                            section: useSub ? sub.title : '',
                            snippet: (useSub ? sub.excerpt : d.excerpt) || '',
                            site: site
                        };
                    });
                });
            }
        };
    }

    function algoliaEngine(cfg) {
        function query(idx, q) {
            return fetch('https://' + idx.app + '-dsn.algolia.net/1/indexes/' + encodeURIComponent(idx.index) + '/query', {
                method: 'POST',
                headers: { 'X-Algolia-Application-Id': idx.app, 'X-Algolia-API-Key': idx.key },
                body: JSON.stringify({ params: 'query=' + encodeURIComponent(q) + '&hitsPerPage=40&attributesToSnippet=content:18&highlightPreTag=%3Cmark%3E&highlightPostTag=%3C%2Fmark%3E' })
            }).then(function (r) { return r.ok ? r.json() : { hits: [] }; }).catch(function () { return { hits: [] }; });
        }
        function hit(h) {
            var hi = h.hierarchy || {};
            var hl = (h._highlightResult && h._highlightResult.hierarchy) || {};
            var section = '';
            for (var i = 6; i >= 2; i--) {
                if (hi['lvl' + i]) { section = (hl['lvl' + i] && hl['lvl' + i].value) || hi['lvl' + i]; break; }
            }
            return {
                url: h.url,
                page: (hl.lvl1 && hl.lvl1.value) || hi.lvl1 || (hl.lvl0 && hl.lvl0.value) || hi.lvl0 || h.url,
                section: section,
                snippet: (h._snippetResult && h._snippetResult.content && h._snippetResult.content.value) || '',
                site: siteOf(h.url, cfg) || 'Other'
            };
        }
        return {
            ranked: false,
            preload: function () {},
            search: function (q) {
                return Promise.all(cfg.indexes.map(function (idx) { return query(idx, q); })).then(function (results) {
                    var out = [];
                    results.forEach(function (res) { (res.hits || []).forEach(function (h) { if (h.url) { out.push(hit(h)); } }); });
                    return out;
                });
            }
        };
    }

    // keep only <mark> from the engines' highlighting
    function safe(html) {
        var t = document.createElement('textarea');
        t.innerHTML = String(html || '').replace(/<mark>/g, '\u0001').replace(/<\/mark>/g, '\u0002').replace(/<[^>]*>/g, '');
        var d = document.createElement('div');
        d.textContent = t.value;
        return d.innerHTML.replace(/\u0001/g, '<mark>').replace(/\u0002/g, '</mark>');
    }

    function groupHits(hits, cfg, engine, mode) {
        var seen = {};
        var groups = {};
        var order = [];
        var mine = cfg.siteLabel;
        hits.forEach(function (h) {
            var page = h.url.split('#')[0];
            if (seen[page]) { return; }
            seen[page] = true;
            if (!groups[h.site]) { groups[h.site] = []; order.push(h.site); }
            groups[h.site].push(h);
        });
        if (cfg.scope === 'site') {
            // only this site: one list, no site names
            var flat = [];
            order.forEach(function (label) { flat = flat.concat(groups[label]); });
            return [{ label: '', hits: flat.slice(0, cfg.show) }];
        }
        var fixed = cfg.sites.map(function (s) { return s.label; });
        order.sort(function (a, b) {
            if (mode === 'home' && mine) {
                if (a === mine) { return -1; }
                if (b === mine) { return 1; }
            }
            // Pagefind ranks all sites together: keep its order; Algolia: a fixed site order
            return engine.ranked ? 0 : fixed.indexOf(a) - fixed.indexOf(b);
        });
        return order.map(function (label) {
            return { label: label, hits: groups[label].slice(0, mode === 'home' && label === mine ? 6 : 3) };
        });
    }

    // searches go to Google Analytics as the GA4 'search' event (through Google Tag Manager)
    function track(q) {
        if (!q || q.length < 3) { return; }
        if (window.dataLayer && window.dataLayer.push) { window.dataLayer.push({ event: 'search', search_term: q }); }
        else if (typeof window.gtag === 'function') { window.gtag('event', 'search', { search_term: q }); }
    }

    function searchBox(input, cfg, engine, mode) {
        var form = input.form;
        var box = document.createElement('div');
        box.className = 'aimms-search-results aimms-search-' + mode;
        box.setAttribute('role', 'listbox');
        box.hidden = true;
        (form || input.parentNode).appendChild(box);
        if (form) { form.classList.add('aimms-search-form'); }
        input.setAttribute('autocomplete', 'off');
        var timer = null;
        var tracker = null;
        var tracked = '';
        var last = '';
        var active = -1;

        function links() { return box.querySelectorAll('a.aimms-search-hit'); }
        function setActive(i) {
            var all = links();
            if (!all.length) { return; }
            active = (i + all.length) % all.length;
            all.forEach(function (a, k) { a.classList.toggle('active', k === active); });
            all[active].scrollIntoView({ block: 'nearest' });
        }
        function close() { box.hidden = true; active = -1; }
        function report(q) {
            clearTimeout(tracker);
            if (q && q !== tracked) { tracked = q; track(q); }
        }

        function render(groups, q) {
            box.innerHTML = '';
            active = -1;
            var total = 0;
            groups.forEach(function (g) {
                if (!g.hits.length) { return; }
                if (g.label) {
                    var head = document.createElement('div');
                    head.className = 'aimms-search-group';
                    head.textContent = g.label;
                    box.appendChild(head);
                }
                g.hits.forEach(function (h) {
                    var a = document.createElement('a');
                    a.className = 'aimms-search-hit';
                    a.href = h.url;
                    a.setAttribute('role', 'option');
                    a.innerHTML = '<span class="aimms-search-page">' + safe(h.page) + '</span>' +
                        (h.section ? '<span class="aimms-search-section">' + safe(h.section) + '</span>' : '') +
                        (h.snippet ? '<span class="aimms-search-snippet">' + safe(h.snippet) + '</span>' : '');
                    a.addEventListener('click', function () { report(q); });
                    box.appendChild(a);
                    total += 1;
                });
            });
            if (!total) {
                var none = document.createElement('div');
                none.className = 'aimms-search-empty';
                none.textContent = 'No results for "' + q + '"';
                box.appendChild(none);
            }
            var foot = document.createElement('a');
            foot.className = 'aimms-search-all';
            foot.href = cfg.searchPage + '?q=' + encodeURIComponent(q) + '&check_keywords=yes&area=default';
            foot.textContent = 'All results in ' + (cfg.siteLabel || 'this site');
            box.appendChild(foot);
            box.hidden = false;
            clearTimeout(tracker);
            tracker = setTimeout(function () { report(q); }, 2000);
        }

        function run() {
            var q = input.value.trim();
            if (q === last && !box.hidden) { return; }
            last = q;
            if (q.length < 2) { close(); return; }
            engine.search(q, mode).then(function (hits) {
                if (!hits || input.value.trim() !== q) { return; }
                render(groupHits(hits, cfg, engine, mode), q);
            });
        }

        input.addEventListener('focus', function () {
            engine.preload();
            if (input.value.trim().length >= 2 && box.childNodes.length) { box.hidden = false; }
        });
        input.addEventListener('input', function () {
            clearTimeout(timer);
            timer = setTimeout(run, 120);
        });
        input.addEventListener('keydown', function (e) {
            if (box.hidden) { return; }
            if (e.key === 'ArrowDown') { e.preventDefault(); setActive(active + 1); }
            else if (e.key === 'ArrowUp') { e.preventDefault(); setActive(active - 1); }
            else if (e.key === 'Escape') { close(); }
            else if (e.key === 'Enter' && active >= 0) { e.preventDefault(); report(input.value.trim()); location.href = links()[active].href; }
        });
        if (form) { form.addEventListener('submit', function () { report(input.value.trim()); }); }
        document.addEventListener('click', function (e) {
            if (!box.contains(e.target) && e.target !== input && !(e.target.closest && e.target.closest('.aimms-home-suggestions'))) { close(); }
        });
    }

    /* ---------- Contact support: the dialog with the three steps ---------- */
    function setupSupport() {
        var dlg = document.querySelector('.aimms-support');
        var scrim = document.querySelector('.aimms-support-scrim');
        if (!dlg || !scrim) { return; }
        var back = null;
        function open(e) {
            e.preventDefault();
            back = document.activeElement;
            dlg.hidden = false;
            scrim.hidden = false;
            document.documentElement.classList.add('aimms-support-open');
            dlg.querySelector('.aimms-support-close').focus();
        }
        function close() {
            dlg.hidden = true;
            scrim.hidden = true;
            document.documentElement.classList.remove('aimms-support-open');
            if (back && back.focus) { back.focus(); }
        }
        document.querySelectorAll('[data-aimms-support]').forEach(function (a) { a.addEventListener('click', open); });
        dlg.querySelector('.aimms-support-close').addEventListener('click', close);
        scrim.addEventListener('click', close);
        document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && !dlg.hidden) { close(); } });
        var copy = dlg.querySelector('.aimms-support-copy');
        var mail = dlg.querySelector('.aimms-support-mail code');
        if (copy && mail && navigator.clipboard) {
            copy.addEventListener('click', function () {
                var label = copy.textContent;
                navigator.clipboard.writeText(mail.textContent.trim()).then(function () {
                    copy.textContent = 'Copied';
                    setTimeout(function () { copy.textContent = label; }, 1600);
                });
            });
        } else if (copy) { copy.hidden = true; }
    }

    // The parts of the sidebar that come from other sites (the documentation tree in a manual,
    // the sections of each manual on documentation.aimms.com) are built from their
    // aimms-menu.json when the site is built. Read them again here, so a menu change on one
    // site shows up on the others without rebuilding them. Only on the same origin: the
    // staging sites on GitLab Pages keep the menu of their build. See menus.py.
    function menuJsonUrl(url) {
        var u;
        try { u = new URL(url, location.href); } catch (e) { return null; }
        if (u.origin !== location.origin) { return null; }
        // a new key every hour, in case a CDN keeps the file longer than the browser does
        u.searchParams.set('v', String(Math.floor(Date.now() / 3600000)));
        return u.href;
    }

    function loadMenu(url) {
        var u = menuJsonUrl(url);
        if (!u || !window.fetch) { return Promise.resolve(null); }
        return fetch(u, { cache: 'no-cache' })
            .then(function (r) { return r.ok ? r.json() : null; })
            .then(function (m) { return m && Array.isArray(m.items) && m.items.length ? m : null; })
            .catch(function () { return null; });
    }

    function absoluteUrl(url, base) {
        try { return new URL(url, base).href; } catch (e) { return url; }
    }

    function siteRootOf(url) {
        var u = url.split('#')[0].replace(/index\.html$/, '');
        return /\/$/.test(u) ? u : u + '/';
    }

    // the text of a menu link, without touching the expand button inside it
    function linkTitle(a) {
        return Array.prototype.filter.call(a.childNodes, function (n) { return n.nodeType === 3; })
            .map(function (n) { return n.nodeValue; }).join('').trim();
    }

    function setLinkTitle(a, title) {
        if (linkTitle(a) === title) { return; }
        Array.prototype.forEach.call(a.childNodes, function (n) { if (n.nodeType === 3) { n.remove(); } });
        a.appendChild(document.createTextNode(title));
    }

    function menuLink(url, title, level) {
        var li = document.createElement('li');
        li.className = 'toctree-l' + level;
        var a = document.createElement('a');
        a.className = 'reference external';
        a.href = url;
        a.appendChild(document.createTextNode(title));
        li.appendChild(a);
        return li;
    }

    function signature(list) {
        return Array.prototype.map.call(list, function (li) {
            var a = li.querySelector(':scope > a');
            return a ? a.href + '|' + linkTitle(a) : '';
        }).join('\n');
    }

    // the expand button rtd's script adds at load; items built later need their own
    // rtd's script puts a + on every item that has a sub list when it starts (after the page
    // has loaded). Before that, leave it to rtd: adding one here would give two.
    function rtdStarted() {
        var nav = window.SphinxRtdTheme && window.SphinxRtdTheme.Navigation;
        return !nav || !!nav.navBar;
    }

    function ensureExpand(li) {
        if (!rtdStarted()) { return; }
        var a = li.querySelector(':scope > a');
        if (!a || !li.querySelector(':scope > ul') || a.querySelector('button.toctree-expand')) { return; }
        var b = document.createElement('button');
        b.className = 'toctree-expand';
        b.setAttribute('title', 'Open/close menu');
        b.addEventListener('click', function (e) {
            e.preventDefault();
            e.stopPropagation();
            li.classList.toggle('current');
        });
        a.insertBefore(b, a.firstChild);
    }

    // the links of a list and of everything under it, to see whether a tree changed
    function deepSignature(list) {
        return Array.prototype.map.call(list, function (li) {
            var ul = li.querySelector(':scope > ul');
            return signature([li]) + (ul ? '[' + deepSignature(ul.children) + ']' : '');
        }).join('\n');
    }

    function subSignature(li) {
        var ul = li.querySelector(':scope > ul');
        return ul ? deepSignature(ul.children) : '';
    }

    // a whole tree from aimms-menu.json, the same at every level as Sphinx's own menu
    function menuTree(items, base, level) {
        return (items || []).map(function (it) {
            var li = menuLink(absoluteUrl(it.url, base), it.title, level);
            if (it.items && it.items.length) {
                var ul = document.createElement('ul');
                menuTree(it.items, base, level + 1).forEach(function (n) { ul.appendChild(n); });
                li.appendChild(ul);
                ensureExpand(li);
            }
            return li;
        });
    }

    function refreshParentMenu() {
        var ul = document.querySelector('.wy-menu-vertical ul[data-aimms-menu]');
        if (!ul) { return; }
        var parent = ul.getAttribute('data-aimms-parent') || '';
        loadMenu(ul.getAttribute('data-aimms-menu')).then(function (menu) {
            if (!menu) { return; }
            var own = ul.querySelector(':scope > li.aimms-this-site');
            var site = own ? own.getAttribute('data-aimms-site') : '';
            var existing = {};
            Array.prototype.forEach.call(ul.children, function (li) {
                var a = li.querySelector(':scope > a');
                if (a && li !== own) { existing[a.href] = li; }
            });
            var before = Array.prototype.map.call(ul.children, function (li) {
                return signature([li]) + '{' + (li === own ? '' : subSignature(li)) + '}';
            }).join('\n');
            var items = [], after = [];
            menu.items.forEach(function (it) {
                var url = absoluteUrl(it.url, parent);
                if (own && siteRootOf(url) === site) {
                    if (items.indexOf(own) < 0) {
                        items.push(own);
                        after.push(signature([own]) + '{}');
                    }
                    return;
                }
                var subs = menuTree(it.items, parent, 2);
                var li = existing[url] || menuLink(url, it.title, 1);
                var a = li.querySelector(':scope > a');
                setLinkTitle(a, it.title);
                // another manual's sub list comes from that manual (build time), keep it
                if (subs.length || !li.querySelector(':scope > ul') || li.classList.contains('aimms-parent-item')) {
                    var old = li.querySelector(':scope > ul');
                    if (subs.length) {
                        if (!old || deepSignature(old.children) !== deepSignature(subs)) {
                            var nu = document.createElement('ul');
                            subs.forEach(function (n) { nu.appendChild(n); });
                            if (old) { old.replaceWith(nu); } else { li.appendChild(nu); }
                        }
                    } else if (old) {
                        old.remove();
                        var btn = a.querySelector('button.toctree-expand');
                        if (btn) { btn.remove(); }
                    }
                    li.classList.add('aimms-parent-item');
                }
                // another manual (an absolute URL in the parent's menu) without sections of its own
                // in the parent's menu: they come from that manual
                if (!subs.length && it.url.indexOf('://') > 0 && !li.hasAttribute('data-aimms-menu')) {
                    li.classList.remove('aimms-parent-item');
                    li.classList.add('aimms-external-menu');
                    li.setAttribute('data-aimms-menu', siteRootOf(url) + 'aimms-menu.json');
                }
                if (li.hasAttribute('data-aimms-menu')) { prepareExternal(li); }
                ensureExpand(li);
                items.push(li);
                after.push(signature([li]) + '{' + subSignature(li) + '}');
            });
            // this site always stays in the tree, even if the parent dropped it
            if (own && items.indexOf(own) < 0) { items.push(own); after.push(signature([own]) + '{}'); }
            if (after.join('\n') === before) { return; }
            items.forEach(function (li) { ul.appendChild(li); });
            Array.prototype.slice.call(ul.children).forEach(function (li) {
                if (items.indexOf(li) < 0) { li.remove(); }
            });
        });
    }

    // Another manual in the menu. Its tree comes from its own aimms-menu.json, which is only
    // loaded when someone opens its + (a manual like the User's Guide has thousands of pages).
    // It then shows exactly as that manual shows itself, from whichever site, and a change on
    // that manual shows up everywhere without rebuilding the others.
    function fillExternal(li, open) {
        var src = li.getAttribute('data-aimms-menu');
        if (!src || li.getAttribute('data-aimms-loaded')) { return; }
        li.setAttribute('data-aimms-loaded', '1');
        var site = src.replace(/aimms-menu\.json$/, '');
        loadMenu(src).then(function (menu) {
            if (!menu) { li.removeAttribute('data-aimms-loaded'); return; }
            var fresh = menuTree(menu.items, site, 2);
            var ul = li.querySelector(':scope > ul');
            if (ul && deepSignature(fresh) === deepSignature(ul.children)) { return; }
            if (!ul) { ul = document.createElement('ul'); li.appendChild(ul); }
            ul.textContent = '';
            fresh.forEach(function (n) { ul.appendChild(n); });
            ensureExpand(li);
            // the + of an empty list does nothing in rtd's script: open it once it is filled
            if (open) {
                li.classList.add('current');
                li.setAttribute('aria-expanded', 'true');
            }
        });
    }

    // every manual has sections: give it its + even when this site was built before that
    // manual published its menu (the + then loads the tree)
    function prepareExternal(li) {
        if (!li.querySelector(':scope > ul')) {
            // only where the browser can read that manual's menu (not on the staging sites)
            if (!menuJsonUrl(li.getAttribute('data-aimms-menu') || '')) { return; }
            li.appendChild(document.createElement('ul'));
        }
        ensureExpand(li);
        if (li.classList.contains('current')) { fillExternal(li); }
    }

    function refreshExternalMenus() {
        document.querySelectorAll('.wy-menu-vertical li.aimms-external-menu[data-aimms-menu]').forEach(prepareExternal);
    }

    // one listener for all of them: rtd's own buttons and the ones added here
    document.addEventListener('click', function (e) {
        var b = e.target.closest && e.target.closest('.wy-menu-vertical li.aimms-external-menu > a > button.toctree-expand');
        if (b) {
            var li = b.closest('li');
            fillExternal(li, !li.querySelector(':scope > ul > li'));
        }
    }, true);

    ready(function () {
        placePageMeta();
        buildPageHeader();
        setupCopyMarkdown();
        setupUsedOnPage();
        setupDownloads();
        setupRelated();
        setupMoreIn();
        hideEmptyLocalToc();
        stickyLocalToc();
        setupSearch();
        setupSupport();
        refreshExternalMenus();
        refreshParentMenu();
    });
})();
