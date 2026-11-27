# -*- coding: utf-8 -*-
"""Fetches and parses TurkceAltyazi pages.

This module is independent of Kodi, so the parsing logic can also be tested on
a computer. It uses requests for HTTP (script.module.requests in Kodi).
"""

import html as _html
import re

BASE_URL = "https://turkcealtyazi.org"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
}


class TAError(Exception):
    pass


def imdb_digits(value):
    """'tt0111161' / '0111161' -> '0111161'; '' if invalid."""
    text = str(value or "").strip().lower()
    if text.startswith("tt"):
        text = text[2:]
    return text if text.isdigit() else ""


def title_url(imdb):
    digits = imdb_digits(imdb)
    if not digits:
        return ""
    return "%s/mov/%s/" % (BASE_URL, digits)


def _first(pattern, text, flags=re.S):
    match = re.search(pattern, text, flags)
    return match.group(1) if match else ""


def clean_text(value):
    """Converts an HTML fragment to plain text."""
    if not value:
        return ""
    text = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", value)
    text = re.sub(r"(?i)<br\s*/?>", "\n", text)
    text = re.sub(r"(?i)</p\s*>", "\n", text)
    text = re.sub(r"(?i)<li[^>]*>", "\n- ", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = _html.unescape(text)
    text = text.replace("\r", "")
    text = re.sub(r"[ \t\f\v]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _to_int(value):
    digits = re.sub(r"[^\d]", "", value or "")
    return int(digits) if digits else None


def _to_float(value):
    text = (value or "").replace(",", ".").strip()
    try:
        return float(text)
    except ValueError:
        return None


def parse_title_page(page):
    """Parses the main page of a movie/series."""
    data = {
        "title": "",
        "original_title": "",
        "display_title": "",
        "year": "",
        "rating": None,
        "votes": None,
        "comment_count": None,
        "comments": [],
        "comments_url": "",
        "url": "",
    }

    raw_title = clean_text(_first(r"<title>(.*?)</title>", page))
    raw_title = re.sub(
        r"\s*-\s*TurkceAltyazi\.org\s*$", "", raw_title, flags=re.I
    ).strip()
    year_match = re.search(r"\((\d{4})(?:\s*[\u2013-]\s*\d{4})?\)\s*$", raw_title)
    if year_match:
        data["year"] = year_match.group(1)
        raw_title = raw_title[: year_match.start()].strip()

    parts = [part.strip() for part in raw_title.split(" - ") if part.strip()]
    if parts:
        data["title"] = parts[0]
        if len(parts) > 1:
            data["original_title"] = parts[1]
    data["display_title"] = data["title"]
    if data["year"]:
        data["display_title"] = "%s (%s)" % (data["title"], data["year"])

    data["rating"] = _to_float(_first(r'itemprop="ratingValue">([^<]+)<', page))
    data["votes"] = _to_int(_first(r'itemprop="ratingCount">([^<]+)<', page))

    count = _first(r">Yorum \((\d[\d.,]*)\)<", page)
    if not count:
        count = _first(r"Tüm Yorumlar \((\d[\d.,]*)\)", page)
    data["comment_count"] = _to_int(count)

    href = _first(r'href="([^"]*/yorumlar/[^"]*)"', page)
    if href:
        data["comments_url"] = href if href.startswith("http") else BASE_URL + href

    data["comments"] = parse_title_comments(page)
    return data


def parse_title_comments(page):
    """Parses the comments (usually 3) on the main page."""
    comments = []
    blocks = re.split(r'class="nm-comment-msg"', page)[1:]
    for block in blocks:
        author = clean_text(_first(r'itemprop="author"[^>]*>(.*?)</span>', block))
        date = clean_text(
            _first(r"nm-comment-timestamp[^>]*>(.*?)</span>", block)
        )
        text = clean_text(_first(r'itemprop="reviewBody">(.*?)</div>', block))
        if not text:
            continue
        comments.append(
            {
                "author": author,
                "date": date,
                "text": text,
                "rating": None,
                "likes": None,
                "id": "",
            }
        )
    return comments


def parse_comments_page(page):
    """Parses the comments on the first page of the 'Comments' section."""
    comments = []
    seen = set()
    starts = [
        match.start()
        for match in re.finditer(
            r'<div class="yorumlar\d+ nblock nyorumdivv?"', page
        )
    ]
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(page)
        block = page[start:end]

        comment_id = _first(r'id="yib(\d+)"', block)
        if comment_id and comment_id in seen:
            continue

        author = clean_text(_first(r'itemprop="author"[^>]*>(.*?)</span>', block))
        date = clean_text(
            _first(r'itemprop="datePublished"[^>]*>(.*?)</em>', block)
        )
        text = clean_text(_first(r'itemprop="reviewBody">(.*?)</div>', block))
        if not text:
            continue

        rating = _to_int(_first(r'class="yorum-oy">([^<]+)<', block))
        likes = _to_int(
            _first(r'class="ncorner fl mr2 ryes">([^<]+)<', block)
        )

        if comment_id:
            seen.add(comment_id)
        comments.append(
            {
                "author": author,
                "date": date,
                "text": text,
                "rating": rating,
                "likes": likes,
                "id": comment_id,
            }
        )
    return comments


def _get(url, timeout=20):
    """Downloads the page; skips verification if there is an SSL certificate issue."""
    try:
        import requests
    except Exception as exc:  # requests add-on not installed
        raise TAError("requests module not found: %s" % exc)

    try:
        return requests.get(
            url, headers=HEADERS, timeout=timeout, allow_redirects=True
        )
    except requests.exceptions.SSLError:
        # Some Android/Kodi installations may be missing the CA directory.
        return requests.get(
            url,
            headers=HEADERS,
            timeout=timeout,
            allow_redirects=True,
            verify=False,
        )


def fetch_title(imdb):
    """Downloads and parses the movie/series page by IMDb ID."""
    digits = imdb_digits(imdb)
    if not digits:
        raise TAError("No IMDb ID found")

    response = _get(title_url(digits))
    if response.status_code == 404:
        response = _get("%s/find.php?cat=sub&find=tt%s" % (BASE_URL, digits))
    if response.status_code == 404:
        raise TAError("Not found on TurkceAltyazi")
    response.raise_for_status()
    response.encoding = "utf-8"

    data = parse_title_page(response.text)
    data["url"] = response.url
    if not data["title"]:
        raise TAError("Could not parse the page (the TA page may have changed)")

    if not data["comments_url"]:
        match = re.search(r"/mov/(\d+)/([^/]+)\.html", response.url)
        if match:
            data["comments_url"] = "%s/yorumlar/%s/%s.html" % (
                BASE_URL,
                match.group(1),
                match.group(2),
            )
    return data


def fetch_comments(url):
    """Downloads and parses the first page of the 'Comments' section."""
    if not url:
        raise TAError("No comments page URL")
    response = _get(url)
    if response.status_code == 404:
        raise TAError("Comments page not found")
    response.raise_for_status()
    response.encoding = "utf-8"
    comments = parse_comments_page(response.text)
    if not comments:
        raise TAError("Could not parse comments")
    return comments
