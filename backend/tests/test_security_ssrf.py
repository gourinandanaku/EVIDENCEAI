"""Tests for SSRF prevention, IP blocking, and URL validation."""

import pytest
from services.article_service import ArticleService, SSRFValidationError


def test_block_localhost():
    """Verify localhost variations are blocked."""
    with pytest.raises(SSRFValidationError):
        ArticleService.validate_url("http://localhost:8080/admin")

    with pytest.raises(SSRFValidationError):
        ArticleService.validate_url("http://127.0.0.1/secret")

    with pytest.raises(SSRFValidationError):
        ArticleService.validate_url("http://0.0.0.0:5000/api")


def test_block_private_networks():
    """Verify RFC 1918 private subnets are blocked."""
    # 10.x.x.x
    with pytest.raises(SSRFValidationError):
        ArticleService.validate_ip_safety("10.0.0.1")

    # 172.16.x.x
    with pytest.raises(SSRFValidationError):
        ArticleService.validate_ip_safety("172.16.5.10")

    # 192.168.x.x
    with pytest.raises(SSRFValidationError):
        ArticleService.validate_ip_safety("192.168.1.1")


def test_block_cloud_metadata():
    """Verify AWS/GCP/Azure link-local metadata address (169.254.169.254) is blocked."""
    with pytest.raises(SSRFValidationError):
        ArticleService.validate_ip_safety("169.254.169.254")


def test_block_ipv6_loopback():
    """Verify IPv6 loopback is blocked."""
    with pytest.raises(SSRFValidationError):
        ArticleService.validate_ip_safety("::1")


def test_block_disallowed_protocols():
    """Verify non-HTTP protocols are rejected."""
    with pytest.raises(SSRFValidationError):
        ArticleService.validate_url("file:///etc/passwd")

    with pytest.raises(SSRFValidationError):
        ArticleService.validate_url("ftp://ftp.example.com/data")

    with pytest.raises(SSRFValidationError):
        ArticleService.validate_url("gopher://example.com")


def test_allow_public_ip():
    """Verify legitimate public IP addresses pass safety checks."""
    # Google Public DNS (8.8.8.8) and Cloudflare DNS (1.1.1.1)
    ArticleService.validate_ip_safety("8.8.8.8")
    ArticleService.validate_ip_safety("1.1.1.1")
