"""Unit tests for build_ssl_context CA bundle loading."""

from __future__ import annotations

import os
import unittest
from pathlib import Path
from unittest import mock

from eced_watchdog.fetcher import build_ssl_context

CERTS_DIR = Path(__file__).resolve().parent.parent / "certs"
BUNDLED_PEM = CERTS_DIR / "ssl2buy-emea-ov.pem"
_ENV_VARS = ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE")


def _clean_env(**overrides: str) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in _ENV_VARS}
    env.update(overrides)
    return env


def _has_ssl2buy(ctx) -> bool:
    return any("SSL2BUY" in str(cert.get("subject", "")) for cert in ctx.get_ca_certs())


class TestBuildSslContext(unittest.TestCase):
    def test_defaults_load_certifi_without_bundled_intermediate(self) -> None:
        with mock.patch.dict(os.environ, _clean_env(), clear=True):
            ctx = build_ssl_context(None)
        self.assertGreater(len(ctx.get_ca_certs()), 50)
        self.assertFalse(_has_ssl2buy(ctx))

    def test_loads_explicit_cert_path_with_certifi(self) -> None:
        with mock.patch.dict(os.environ, _clean_env(), clear=True):
            ctx = build_ssl_context(BUNDLED_PEM)
        self.assertGreater(len(ctx.get_ca_certs()), 50)
        self.assertTrue(_has_ssl2buy(ctx))

    def test_loads_ssl_cert_file_env_with_certifi(self) -> None:
        with mock.patch.dict(os.environ, _clean_env(SSL_CERT_FILE=str(BUNDLED_PEM)), clear=True):
            ctx = build_ssl_context(None)
        self.assertGreater(len(ctx.get_ca_certs()), 50)
        self.assertTrue(_has_ssl2buy(ctx))

    def test_loads_requests_ca_bundle_env(self) -> None:
        with mock.patch.dict(
            os.environ, _clean_env(REQUESTS_CA_BUNDLE=str(BUNDLED_PEM)), clear=True
        ):
            ctx = build_ssl_context(None)
        self.assertGreater(len(ctx.get_ca_certs()), 50)
        self.assertTrue(_has_ssl2buy(ctx))

    def test_ignores_nonexistent_ssl_cert_file(self) -> None:
        missing = CERTS_DIR / "does-not-exist.pem"
        with mock.patch.dict(os.environ, _clean_env(SSL_CERT_FILE=str(missing)), clear=True):
            ctx = build_ssl_context(None)
        self.assertGreater(len(ctx.get_ca_certs()), 50)
        self.assertFalse(_has_ssl2buy(ctx))


if __name__ == "__main__":
    unittest.main()
