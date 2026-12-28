"""Markdown-link auditing for repository audits."""

from concurrent.futures import ThreadPoolExecutor
import os
import re
import urllib.error
import urllib.parse
import urllib.request

from ._repository_audit_results import record_finding, record_scan_issue

MAX_LINK_CHECK_WORKERS = 8
MIN_PARALLEL_HOSTS = 2
# Each site receives one request at a time and fewer than 50 per minute, so an
# audit does not look like an attack to the sites that a project links to.
HOST_PAUSE_SECONDS = 1.25
MAX_LINKS_PER_HOST = 40
# An outcome is (broken, reason); None means that the link was not checked.
THROTTLED = (None, "The site asked for fewer requests (HTTP 429)")


def _local_link_path(link, root, repository):
    clean = link.split("#")[0].split("?")[0]
    if not clean:
        return None
    if clean.startswith("/"):
        return os.path.join(repository, clean.lstrip("/"))
    return os.path.join(root, clean)


def _inspect_http_link(command, link, parsed):
    if command._is_documentation_placeholder_url(parsed):
        return False, ""
    if parsed.username is not None or parsed.password is not None:
        return True, "Embedded URL credentials are unsafe; network check skipped"
    if parsed.hostname is None:
        return True, "HTTP URL has no hostname"
    try:
        request = urllib.request.Request(
            link,
            headers={"User-Agent": "QZX-Link-Checker"},
        )
        with command._open_url(request, timeout=2.0) as response:
            if response.status >= 400:
                return True, f"HTTP {response.status}"
            return False, ""
    except urllib.error.HTTPError as exc:
        exc.close()
        return THROTTLED if exc.code == 429 else (True, str(exc))
    except Exception as exc:
        return True, str(exc)


def _inspect_link(command, link, root, repository):
    if link.startswith("#"):
        return False, ""
    try:
        parsed = urllib.parse.urlsplit(link)
    except ValueError as exc:
        return True, f"Invalid URL: {exc}"
    scheme = parsed.scheme.casefold()
    if scheme in {"irc", "ircs", "mailto", "sms", "tel", "xmpp"}:
        return False, ""
    if scheme in {"http", "https"}:
        return _inspect_http_link(command, link, parsed)
    target = _local_link_path(link, root, repository)
    if target and not os.path.exists(target):
        return True, "Local file not found"
    return False, ""


def _http_cache_key(link):
    """Identify one page: a fragment never reaches the server."""
    if link.casefold().startswith(("http://", "https://")):
        return link.split("#", 1)[0]
    return None


def _requires_network_fetch(command, link):
    try:
        parsed = urllib.parse.urlsplit(link)
    except ValueError:
        return False
    if parsed.scheme.casefold() not in {"http", "https"}:
        return False
    if command._is_documentation_placeholder_url(parsed):
        return False
    if parsed.username is not None or parsed.password is not None:
        return False
    return parsed.hostname is not None


def _check_host_links(command, links):
    """Check the links of one site in turn, with a pause between requests."""
    outcomes = {}
    for position, link in enumerate(links[:MAX_LINKS_PER_HOST]):
        if position:
            command._pause(HOST_PAUSE_SECONDS)
        outcomes[link] = _inspect_link(command, link, None, None)
        if outcomes[link] == THROTTLED:
            break
    reason = (
        THROTTLED
        if THROTTLED in outcomes.values()
        else (None, f"Only {MAX_LINKS_PER_HOST} links per site are checked in one audit")
    )
    return {link: outcomes.get(link, reason) for link in links}


def _prime_http_link_cache(command, links, root, repository, link_cache):
    hosts = {}
    for _text, link in links:
        page = _http_cache_key(link)
        if page is None or page in link_cache:
            continue
        if _requires_network_fetch(command, page):
            host = urllib.parse.urlsplit(page).hostname.casefold()
            hosts.setdefault(host, {})[page] = None
        else:
            link_cache[page] = _inspect_link(command, page, root, repository)

    def check(pages):
        return _check_host_links(command, list(pages))

    if len(hosts) < MIN_PARALLEL_HOSTS:
        checked = [check(pages) for pages in hosts.values()]
    else:
        workers = min(MAX_LINK_CHECK_WORKERS, len(hosts))
        with ThreadPoolExecutor(max_workers=workers) as executor:
            checked = list(executor.map(check, hosts.values()))
    for outcomes in checked:
        link_cache.update(outcomes)


def _record_link_outcome(results, relative, text, link, outcome):
    broken, reason = outcome
    if broken is None:
        results["unchecked_links"].append(
            {"file": relative, "link": link, "text": text, "reason": reason}
        )
    elif broken:
        _record_broken_link(results, relative, text, link, reason)


def _record_broken_link(results, relative, text, link, reason):
    results["broken_links"].append(
        {
            "file": relative,
            "link": link,
            "text": text,
            "reason": reason,
        }
    )
    record_finding(
        results,
        "low",
        "broken_links",
        f"Broken documentation link in {relative}: {link} ({reason})",
    )


def _link_outcome(command, link, root, repository, link_cache):
    cache_key = _http_cache_key(link)
    if cache_key is not None and cache_key in link_cache:
        return link_cache[cache_key]
    outcome = _inspect_link(command, link, root, repository)
    if cache_key is not None:
        link_cache[cache_key] = outcome
    return outcome


def flush_markdown_links(command, pending_links, repository, results, link_cache):
    if not pending_links:
        return
    links = [(text, link) for _relative, text, link, _root in pending_links]
    _prime_http_link_cache(
        command,
        links,
        repository,
        repository,
        link_cache,
    )
    for relative, text, link, root in pending_links:
        outcome = _link_outcome(command, link, root, repository, link_cache)
        _record_link_outcome(results, relative, text, link, outcome)
    pending_links.clear()


def audit_markdown_links(
    command,
    path,
    root,
    relative,
    repository,
    results,
    link_cache=None,
    pending_links=None,
):
    if link_cache is None:
        link_cache = {}
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as handle:
            links = re.findall(r"\[([^\]]+)\]\(([^)]+)\)", handle.read())
        if pending_links is not None:
            pending_links.extend(
                (relative, text, link, root)
                for text, link in links
            )
            return
        _prime_http_link_cache(command, links, root, repository, link_cache)
        for text, link in links:
            outcome = _link_outcome(command, link, root, repository, link_cache)
            _record_link_outcome(results, relative, text, link, outcome)
    except Exception as exc:
        record_scan_issue(results, relative, "scan_markdown_links", exc)
