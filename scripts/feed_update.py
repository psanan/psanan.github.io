#!/usr/bin/env python3
"""Generate a feed from HTML files."""

import html
import os
import re
import urllib.parse
import xml.sax.saxutils

import html_update
import utils

THIS_DIR = os.path.dirname(os.path.realpath(__file__))
SITE_DIRECTORY = os.path.join(THIS_DIR, "..", "site")
FEED_PATH = os.path.join(THIS_DIR, "..", "site", "atom.xml")
SITE_URL = "https://patricksanan.org"


def _scrape_html(path):
    with open(path, "r", encoding="utf-8") as html_file:
        title = None
        publication_date = None
        updated_date = None
        body_lines = []
        in_body = False
        for line in html_file:
            if title is None and "<title>" in line:
                match = re.search(r"<title>(.*?)</title>", line)
                if match:
                    title = html.unescape(match.group(1).strip())
            if html_update.FOOTER_TAG_PREFIX in line:
                in_body = False
            if in_body:
                body_lines.append(line)
            if html_update.HEADER_TAG_PREFIX in line:
                in_body = True
            if "publication-date" in line:
                # Very inflexible - just expects YYYY-MM-DD (with zeros)
                match = re.search(r'[^\d]*(\d{4}-\d{2}-\d{2}).*', line)
                if match:
                    publication_date = match.group(1)
            if "updated-date" in line:
                # Very inflexible - just expects YYYY-MM-DD (with zeros)
                match = re.search(r'[^\d]*(\d{4}-\d{2}-\d{2}).*', line)
                if match:
                    updated_date = match.group(1)
    return title, publication_date, updated_date, "".join(body_lines).strip()


def _absolutize_urls(body, base_url):
    def _replace(match):
        prefix, quote, url = match.groups()
        return f"{prefix}{quote}{urllib.parse.urljoin(base_url, url)}{quote}"

    return re.sub(r'((?:href|src)\s*=\s*)(["\'])([^"\']+)\2', _replace, body)


def _feed_header(updated_date):
    lines = []

    lines.append('<?xml version="1.0" encoding="utf-8"?>\n')
    lines.append('<feed xmlns="http://www.w3.org/2005/Atom">\n')
    lines.append('<title>patricksanan.org</title>\n')
    lines.append(f'<link href="{SITE_URL}/" rel="alternate"/>\n')
    lines.append(f'<link href="{SITE_URL}/atom.xml" rel="self"/>\n')
    lines.append(f'<updated>{updated_date}T00:00:00Z</updated>\n')
    lines.append('<author><name>Patrick Sanan</name> </author>\n')
    lines.append(f'<id>{SITE_URL}</id>\n')
    lines.append(f'<rights>{utils.copyright_string(html=False)}</rights>\n')
    return lines


def _feed_footer():
    return ['</feed>\n']


def _feed_entry(filename, title, publication_datetime, updated_datetime, body):
    url = f"{SITE_URL}/{filename}"
    title_xml = xml.sax.saxutils.escape(title or filename)
    content_xml = xml.sax.saxutils.escape(_absolutize_urls(body, url))
    lines = []
    lines.append('<entry>\n')
    lines.append(f'<title>{title_xml}</title>\n')
    lines.append(f'<link href="{url}"/>\n')
    lines.append(f'<id>{url}</id>\n')
    lines.append(f'<published>{publication_datetime}T00:00:00Z</published>\n')
    if updated_datetime is not None:
        lines.append(f'<updated>{updated_datetime}T00:00:00Z</updated>\n')
    lines.append(f'<content type="html">{content_xml}</content>\n')
    lines.append('</entry>\n')
    return lines


def _generate_feed():
    entries = []
    for filename in sorted(
        [f for f in os.listdir(SITE_DIRECTORY) if f.endswith(".html")]):
        path = os.path.join(SITE_DIRECTORY, filename)
        title, publication_date, updated_date, body = _scrape_html(path)
        if not updated_date:
            updated_date = publication_date

        print(f"  {filename} published: {publication_date} updated: {updated_date}")

        if publication_date is not None:
            entries.append((filename, title, publication_date, updated_date, body))

    entries.sort(key=lambda e: (e[2], e[3], e[0]), reverse=True)
    feed_updated = max(e[3] for e in entries)

    feed_lines = _feed_header(feed_updated)
    for filename, title, publication_date, updated_date, body in entries:
        feed_lines.extend(
            _feed_entry(filename, title, publication_date, updated_date, body))
    feed_lines.extend(_feed_footer())
    with open(FEED_PATH, "w", encoding="utf-8") as feed_file:
        feed_file.writelines(feed_lines)


def _main():
    _generate_feed()


if __name__ == "__main__":
    _main()
