"""Article extraction service with rigorous SSRF protection and content extraction."""

import ipaddress
import logging
import re
import socket
from typing import Dict, Optional, Tuple
from urllib.parse import urlparse, urljoin
import requests
import trafilatura
from config import Config

logger = logging.getLogger("evidence_ai.article_service")


class SSRFValidationError(ValueError):
    """Raised when a URL violates SSRF security boundaries."""
    pass


class ArticleService:
    """Safely extracts clean readable text and metadata from web articles."""

    # Disallowed IP networks according to IANA / RFC specs
    BLOCKED_NETWORKS = [
        ipaddress.ip_network("0.0.0.0/8"),          # Current network
        ipaddress.ip_network("10.0.0.0/8"),         # RFC 1918 Private
        ipaddress.ip_network("100.64.0.0/10"),      # Shared Address Space (CGNAT)
        ipaddress.ip_network("127.0.0.0/8"),        # Loopback
        ipaddress.ip_network("169.254.0.0/16"),     # Link-Local
        ipaddress.ip_network("172.16.0.0/12"),      # RFC 1918 Private
        ipaddress.ip_network("192.0.0.0/24"),       # IETF Protocol Assignments
        ipaddress.ip_network("192.0.2.0/24"),       # Documentation (TEST-NET-1)
        ipaddress.ip_network("192.88.99.0/24"),     # 6to4 Relay Anycast
        ipaddress.ip_network("192.168.0.0/16"),     # RFC 1918 Private
        ipaddress.ip_network("198.18.0.0/15"),      # Benchmarking
        ipaddress.ip_network("198.51.100.0/24"),    # Documentation (TEST-NET-2)
        ipaddress.ip_network("203.0.113.0/24"),     # Documentation (TEST-NET-3)
        ipaddress.ip_network("224.0.0.0/4"),        # Multicast
        ipaddress.ip_network("240.0.0.0/4"),        # Reserved
        ipaddress.ip_network("255.255.255.255/32"), # Broadcast
        # IPv6
        ipaddress.ip_network("::/128"),             # Unspecified
        ipaddress.ip_network("::1/128"),            # Loopback
        ipaddress.ip_network("fc00::/7"),           # Unique Local Address (ULA)
        ipaddress.ip_network("fe80::/10"),          # Link-Local Unicast
        ipaddress.ip_network("ff00::/8"),           # Multicast
    ]

    @classmethod
    def validate_ip_safety(cls, ip_str: str):
        """Ensure an IP address is public and routable."""
        try:
            ip_obj = ipaddress.ip_address(ip_str)
        except ValueError:
            raise SSRFValidationError(f"Invalid IP address format: {ip_str}")

        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_multicast or ip_obj.is_reserved or ip_obj.is_unspecified:
            raise SSRFValidationError(f"Access to private/internal IP address {ip_str} is forbidden.")

        for net in cls.BLOCKED_NETWORKS:
            if ip_obj in net:
                raise SSRFValidationError(f"Target IP {ip_str} falls within blocked network {net}.")

    @classmethod
    def validate_url(cls, url: str) -> str:
        """Validate URL scheme, structure, and hostname resolution against SSRF attacks."""
        if not url or not isinstance(url, str):
            raise SSRFValidationError("URL cannot be empty.")

        url = url.strip()
        parsed = urlparse(url)

        if parsed.scheme.lower() not in ("http", "https"):
            raise SSRFValidationError(f"Disallowed protocol '{parsed.scheme}'. Only HTTP and HTTPS are permitted.")

        hostname = parsed.hostname
        if not hostname:
            raise SSRFValidationError("Missing hostname in URL.")

        # Block localhost variants explicitly
        if hostname.lower() in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
            raise SSRFValidationError(f"Host '{hostname}' is not permitted.")

        # Resolve DNS to examine actual destination IP addresses
        port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
        try:
            addr_info = socket.getaddrinfo(hostname, port, proto=socket.IPPROTO_TCP)
        except socket.gaierror as e:
            raise SSRFValidationError(f"Could not resolve host '{hostname}': {e}")

        if not addr_info:
            raise SSRFValidationError(f"No IP addresses resolved for '{hostname}'.")

        for entry in addr_info:
            sockaddr = entry[4]
            ip_str = sockaddr[0]
            cls.validate_ip_safety(ip_str)

        return url

    @classmethod
    def fetch_url_content(cls, url: str) -> Tuple[str, str]:
        """Safely fetch HTML with redirect validation, size limits, and timeouts."""
        current_url = cls.validate_url(url)
        max_redirects = 5
        timeout = Config.REQUEST_TIMEOUT_SECONDS
        max_bytes = Config.MAX_ARTICLE_DOWNLOAD_BYTES

        session = requests.Session()
        session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36 EvidenceAI/1.0"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        })

        for _ in range(max_redirects):
            # Validate current URL before initiating request
            cls.validate_url(current_url)

            resp = session.get(
                current_url,
                allow_redirects=False,
                timeout=timeout,
                stream=True,
            )

            # Check redirect status
            if resp.is_redirect or resp.status_code in (301, 302, 303, 307, 308):
                location = resp.headers.get("Location")
                if not location:
                    raise ValueError(f"Redirect response from {current_url} missing Location header.")
                current_url = urljoin(current_url, location)
                continue

            resp.raise_for_status()

            # Enforce size limits while reading content
            content_chunks = []
            downloaded = 0
            for chunk in resp.iter_content(chunk_size=16384):
                downloaded += len(chunk)
                if downloaded > max_bytes:
                    raise ValueError(f"Article payload exceeded {max_bytes / (1024*1024):.1f}MB limit.")
                content_chunks.append(chunk)

            raw_bytes = b"".join(content_chunks)
            encoding = resp.encoding or "utf-8"
            try:
                html_text = raw_bytes.decode(encoding, errors="replace")
            except Exception:
                html_text = raw_bytes.decode("utf-8", errors="replace")

            return html_text, current_url

        raise ValueError("Too many redirects while retrieving article.")

    @classmethod
    def extract_article(cls, url: str) -> Dict[str, Optional[str]]:
        """Download URL and extract clean body text, title, and metadata."""
        html_content, final_url = cls.fetch_url_content(url)

        # Extract using Trafilatura
        extracted_text = trafilatura.extract(
            html_content,
            include_comments=False,
            include_tables=True,
            no_fallback=False,
            favor_precision=True,
        )

        metadata = trafilatura.extract_metadata(html_content)
        title = metadata.title if metadata and metadata.title else None

        # Fallback if trafilatura extracts minimal text
        if not extracted_text or len(extracted_text.strip()) < 80:
            # Simple fallback stripping scripts/styles
            cleaned = re.sub(r"<(script|style).*?>.*?</\1>", "", html_content, flags=re.DOTALL | re.IGNORECASE)
            cleaned = re.sub(r"<[^>]+>", " ", cleaned)
            cleaned = re.sub(r"\s+", " ", cleaned).strip()
            extracted_text = cleaned[:15000]

        if not title:
            match = re.search(r"<title>(.*?)</title>", html_content, flags=re.IGNORECASE | re.DOTALL)
            if match:
                title = re.sub(r"\s+", " ", match.group(1)).strip()
            else:
                title = urlparse(final_url).netloc

        # Cap text to 25,000 chars to avoid memory/token blowout
        body = extracted_text.strip()[:25000] if extracted_text else ""

        return {
            "title": title,
            "text": body,
            "final_url": final_url,
            "author": metadata.author if metadata else None,
            "date": metadata.date if metadata else None,
        }
