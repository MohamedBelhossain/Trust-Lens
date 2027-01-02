"""Bounded, SSRF-resistant HTML evidence collection for a user-submitted shop URL."""
from __future__ import annotations

import http.client
import hashlib
import io
import ipaddress
import json
import re
import socket
import ssl
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit, urlunsplit

from person1_image_intelligence.src.image_hashing import hash_to_hex, perceptual_hash

MAX_BYTES = 1_500_000
TIMEOUT = 8
USER_AGENT = "TRUSTLENS/1.0 (shop safety review)"


class ScanError(ValueError):
    pass


def _public_addresses(host: str, port: int) -> list[str]:
    try:
        rows = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise ScanError("The shop host could not be resolved.") from exc
    addresses = list(dict.fromkeys(row[4][0] for row in rows))
    if not addresses:
        raise ScanError("The shop host has no network address.")
    for address in addresses:
        ip = ipaddress.ip_address(address)
        if not ip.is_global:
            raise ScanError("This address is not a public website and cannot be scanned.")
    return addresses


class _PinnedHTTPConnection(http.client.HTTPConnection):
    def __init__(self, host: str, port: int, address: str):
        super().__init__(host, port, timeout=TIMEOUT)
        self.address = address

    def connect(self):
        self.sock = socket.create_connection((self.address, self.port), self.timeout)


class _PinnedHTTPSConnection(_PinnedHTTPConnection):
    def connect(self):
        raw = socket.create_connection((self.address, self.port), self.timeout)
        context = ssl.create_default_context()
        self.sock = context.wrap_socket(raw, server_hostname=self.host)


def _fetch(url: str) -> tuple[str, str, str]:
    for redirect in range(4):
        parsed = urlsplit(url)
        scheme, host = parsed.scheme.lower(), parsed.hostname
        if scheme not in {"http", "https"} or not host or parsed.username or parsed.password:
            raise ScanError("Enter a public HTTP or HTTPS shop URL without credentials.")
        port = parsed.port or (443 if scheme == "https" else 80)
        addresses = _public_addresses(host, port)
        path = urlunsplit(("", "", parsed.path or "/", parsed.query, ""))
        connection_type = _PinnedHTTPSConnection if scheme == "https" else _PinnedHTTPConnection
        connection = connection_type(host, port, addresses[0])
        authority_host = f"[{host}]" if ":" in host else host
        default_port = 443 if scheme == "https" else 80
        authority = authority_host if port == default_port else f"{authority_host}:{port}"
        try:
            connection.request("GET", path, headers={"Host": authority, "User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml", "Connection": "close"})
            response = connection.getresponse()
            if response.status in {301, 302, 303, 307, 308}:
                location = response.getheader("Location")
                if not location or redirect == 3:
                    raise ScanError("This address redirected too many times")
                url = urljoin(url, location)
                continue
            if response.status < 200 or response.status >= 400:
                raise ScanError(f"This address returned HTTP {response.status}")
            content_type = (response.getheader("Content-Type") or "").lower()
            if "html" not in content_type and "text/" not in content_type:
                raise ScanError("This address did not return a readable web page")
            body = response.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                body = body[:MAX_BYTES]
            charset = "utf-8"
            match = re.search(r"charset=([\w.-]+)", content_type)
            if match:
                charset = match.group(1)
            try:
                text = body.decode(charset, errors="replace")
            except LookupError:
                text = body.decode("utf-8", errors="replace")
            return url, text, content_type
        except (OSError, http.client.HTTPException, ssl.SSLError) as exc:
            raise ScanError("This address could not be retrieved") from exc
        finally:
            connection.close()
    raise ScanError("This address redirected too many times")


def _fetch_image_fingerprint(url: str) -> str | None:
    """Fetch one bounded public image and return its 64-bit perceptual hash."""
    for redirect in range(4):
        parsed = urlsplit(url)
        scheme, host = parsed.scheme.lower(), parsed.hostname
        if scheme not in {"http", "https"} or not host or parsed.username or parsed.password:
            return None
        try:
            port = parsed.port or (443 if scheme == "https" else 80)
            address = _public_addresses(host, port)[0]
        except (ScanError, ValueError):
            return None
        path = urlunsplit(("", "", parsed.path or "/", parsed.query, ""))
        kind = _PinnedHTTPSConnection if scheme == "https" else _PinnedHTTPConnection
        connection = kind(host, port, address)
        authority_host = f"[{host}]" if ":" in host else host
        default_port = 443 if scheme == "https" else 80
        authority = authority_host if port == default_port else f"{authority_host}:{port}"
        try:
            connection.request("GET", path, headers={"Host": authority, "User-Agent": USER_AGENT, "Accept": "image/*", "Connection": "close"})
            response = connection.getresponse()
            if response.status in {301, 302, 303, 307, 308}:
                location = response.getheader("Location")
                if not location or redirect == 3: return None
                url = urljoin(url, location)
                continue
            content_type = (response.getheader("Content-Type") or "").lower()
            if response.status != 200 or not content_type.startswith("image/"): return None
            body = response.read(3_000_001)
            if len(body) > 3_000_000: return None
            bits = perceptual_hash(io.BytesIO(body))
            return hash_to_hex(bits)
        except (OSError, http.client.HTTPException, ssl.SSLError, ValueError):
            return None
        finally:
            connection.close()
    return None


class _PageEvidence(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = False
        self.title_text = []
        self.meta: dict[str, str] = {}
        self.jsonld: list[str] = []
        self.in_jsonld = False
        self.jsonld_text: list[str] = []
        self.mail_domains: set[str] = set()
        self.links: set[str] = set()
        self.has_logo = False
        self.has_img = False
        self.has_refund = False
        self.has_card = False
        self.has_crypto = False
        self.has_cod = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title": self.title = True
        if tag == "meta":
            key = (attrs.get("property") or attrs.get("name") or "").lower()
            if key and attrs.get("content"): self.meta[key] = attrs["content"].strip()
        if tag == "script" and (attrs.get("type") or "").lower() == "application/ld+json":
            self.in_jsonld = True
            self.jsonld_text = []
        if tag == "a":
            href = attrs.get("href", "")
            if href.startswith("mailto:"):
                domain = href.split("@")[-1].split("?")[0].lower()
                if domain: self.mail_domains.add(domain)
            low = href.lower()
            if "trustpilot.com" in low or "sitejabber.com" in low: self.links.add(low)
        if tag == "img":
            self.has_img = True
            if any(k in (attrs.get("class", "") + " " + attrs.get("alt", "")).lower() for k in ("logo", "brand")): self.has_logo = True
        text = " ".join(str(value) for value in attrs.values() if isinstance(value, str)).lower()
        self.has_refund |= any(word in text for word in ("refund", "return policy", "money back"))
        self.has_card |= any(word in text for word in ("visa", "mastercard", "credit card", "paypal", "stripe"))
        self.has_crypto |= any(word in text for word in ("bitcoin", "crypto", "ethereum"))
        self.has_cod |= any(word in text for word in ("cash on delivery", "cod payment"))

    def handle_endtag(self, tag):
        if tag == "title": self.title = False
        if tag == "script" and self.in_jsonld:
            self.jsonld.append("".join(self.jsonld_text))
            self.in_jsonld = False

    def handle_data(self, data):
        if self.title: self.title_text.append(data)
        if self.in_jsonld: self.jsonld_text.append(data)
        low = data.lower()
        self.has_refund |= any(word in low for word in ("refund policy", "returns accepted", "money-back guarantee"))
        self.has_card |= any(word in low for word in ("visa", "mastercard", "paypal", "credit card"))
        self.has_crypto |= any(word in low for word in ("bitcoin", "cryptocurrency", "crypto payment"))
        self.has_cod |= "cash on delivery" in low


def _flatten_jsonld(value):
    if isinstance(value, list):
        for item in value: yield from _flatten_jsonld(item)
    elif isinstance(value, dict):
        if "@graph" in value: yield from _flatten_jsonld(value["@graph"])
        yield value


def _product_details(parser: _PageEvidence) -> dict:
    details = {"title": None, "price": None, "currency": None, "category": None}
    for raw in parser.jsonld:
        try:
            data = json.loads(raw)
        except (ValueError, TypeError):
            continue
        for item in _flatten_jsonld(data):
            kind = item.get("@type", [])
            if isinstance(kind, str): kind = [kind]
            if "Product" not in kind: continue
            details["title"] = details["title"] or item.get("name")
            details["category"] = details["category"] or item.get("category")
            offer = item.get("offers") or {}
            if isinstance(offer, list): offer = offer[0] if offer else {}
            if isinstance(offer, dict):
                try: details["price"] = float(offer.get("price") or offer.get("lowPrice"))
                except (ValueError, TypeError): pass
                details["currency"] = offer.get("priceCurrency")
            return details
    return details


def scan_shop_page(submitted_url: str) -> dict:
    final_url, html, content_type = _fetch(submitted_url)
    parser = _PageEvidence()
    parser.feed(html)
    parsed = urlsplit(final_url)
    host = parsed.hostname or ""
    page_title = " ".join(" ".join(parser.title_text).split())[:300]
    title = parser.meta.get("og:title") or parser.meta.get("twitter:title") or page_title
    details = _product_details(parser)
    title = details["title"] or title
    email_type = 1 if any(domain == host or domain.endswith("." + host) for domain in parser.mail_domains) else (2 if parser.mail_domains else None)
    signals = {
        "shop_domain_length": len(host.split(".")[0]), "shop_tld_length": len(host.rsplit(".", 1)[-1]),
        "shop_www_present": host.lower().startswith("www."), "shop_url_digit_count": sum(c.isdigit() for c in final_url),
        "shop_url_letter_count": sum(c.isalpha() for c in final_url), "shop_url_dot_count": final_url.count("."), "shop_url_hyphen_count": final_url.count("-"),
        "shop_card_payment": parser.has_card, "shop_refund_payment": parser.has_refund, "shop_cash_on_delivery": parser.has_cod,
        "shop_crypto_payment": parser.has_crypto, "shop_contact_email_type": email_type, "shop_has_logo": parser.has_logo,
        "shop_has_trustpilot": any("trustpilot.com" in item for item in parser.links), "shop_has_sitejabber": any("sitejabber.com" in item for item in parser.links),
    }
    image_url = parser.meta.get("og:image") or parser.meta.get("twitter:image")
    if image_url: image_url = urljoin(final_url, image_url)
    image_fingerprint = _fetch_image_fingerprint(image_url) if image_url else None
    evidence = {
        "submitted_url": submitted_url, "final_url": final_url, "domain": host, "page_title": page_title or None,
        "product_title": title or None, "price": details["price"], "currency": details["currency"], "category": details["category"],
        "primary_image_url": image_url, "image_fingerprint": image_fingerprint,
        "observed": [key for key, value in signals.items() if value is not None],
        "not_observed": ["domain age", "seller history", "independent review score", "image reuse comparison" if image_fingerprint else "product image fingerprint", "market price comparison"],
        "page_content_type": content_type.split(";", 1)[0],
    }
    return {"listing_data": {"product_id": "shop-" + re.sub(r"[^a-z0-9.-]", "", host.lower()), "listing_id": "url-" + hashlib.sha256(final_url.encode()).hexdigest()[:24], "title": title or host, "category": details["category"] or "", "price": details["price"], "currency": details["currency"], "url": final_url, **signals}, "evidence": evidence}


def address_only_scan(submitted_url: str, reason: str) -> dict:
    """Report skeleton built from the address alone when the page cannot be read.

    The report still carries the address signals and the trained URL model; it
    says plainly that the page itself was not read and why.
    """
    raw = submitted_url if "://" in submitted_url else "https://" + submitted_url
    parsed = urlsplit(raw)
    host = (parsed.hostname or "").lower()
    signals = {
        "shop_domain_length": len(host.split(".")[0]) if host else None,
        "shop_tld_length": len(host.rsplit(".", 1)[-1]) if "." in host else None,
        "shop_www_present": host.startswith("www."),
        "shop_url_digit_count": sum(c.isdigit() for c in submitted_url),
        "shop_url_letter_count": sum(c.isalpha() for c in submitted_url),
        "shop_url_dot_count": submitted_url.count("."),
        "shop_url_hyphen_count": submitted_url.count("-"),
        "shop_card_payment": None,
        "shop_refund_payment": None,
        "shop_cash_on_delivery": None,
        "shop_crypto_payment": None,
        "shop_contact_email_type": None,
        "shop_has_logo": None,
        "shop_has_trustpilot": None,
        "shop_has_sitejabber": None,
    }
    evidence = {
        "submitted_url": submitted_url,
        "final_url": raw,
        "domain": host,
        "page_title": None,
        "product_title": None,
        "price": None,
        "currency": None,
        "category": None,
        "primary_image_url": None,
        "image_fingerprint": None,
        "observed": [key for key, value in signals.items() if value is not None],
        "not_observed": [
            "page content",
            "domain age",
            "seller history",
            "independent review score",
            "product image fingerprint",
            "market price comparison",
        ],
        "page_content_type": None,
        "page_read": False,
        "page_error": reason,
    }
    listing = {
        "product_id": "shop-" + re.sub(r"[^a-z0-9.-]", "", host.lower()),
        "listing_id": "url-" + hashlib.sha256(raw.encode()).hexdigest()[:24],
        "title": host or submitted_url,
        "category": "",
        "price": None,
        "currency": None,
        "url": raw,
        **signals,
    }
    return {"listing_data": listing, "evidence": evidence}
