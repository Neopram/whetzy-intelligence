import base64
import json
import unittest
from datetime import datetime, timedelta, timezone

from wi.whetzy_github_reader import (
    GitHubAppInstallationTokenProvider,
    GitHubReadOnlyCredential,
    WhetzySourceReadDenied,
)


class FakeSecretManager:
    def __init__(self, value):
        self.value = value
        self.reads = []

    def get_secret(self, secret_id):
        self.reads.append(secret_id)
        return self.value


class FakeResponse:
    def __init__(self, payload, *, status=201, url=None):
        self.payload = json.dumps(payload).encode("utf-8")
        self.status = status
        self.url = url or (
            "https://api.github.com/app/installations/12345/access_tokens"
        )

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def geturl(self):
        return self.url

    def read(self, size=-1):
        return self.payload[:size]


class GitHubAppInstallationTokenProviderTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc)
        self.clock = lambda: self.now.timestamp()
        self.secret_manager = FakeSecretManager(b"synthetic-private-key-pem")
        self.payload = {
            "token": "ghs_APPID_JWT.synthetic-stateless-token-format",
            "expires_at": (self.now + timedelta(hours=1)).isoformat(),
            "permissions": {"contents": "read", "metadata": "read"},
            "repositories": [
                {"id": 123, "name": "whetzy", "full_name": "Neopram/whetzy"}
            ],
        }
        self.seen = []

        def opener(request, timeout):
            self.seen.append((request, timeout))
            return FakeResponse(self.payload)

        self.provider = GitHubAppInstallationTokenProvider(
            secret_manager=self.secret_manager,
            app_client_id="Iv1.synthetic-client-id",
            installation_id=12345,
            private_key_secret_id="whetzy-github-app-private-key",
            opener=opener,
            timeout_seconds=7,
            clock=self.clock,
        )
        self.provider._create_app_jwt = lambda: "synthetic.app.jwt"

    def test_requests_exact_repository_and_read_only_permissions(self):
        credential = self.provider.get_read_only_credential(repository="Neopram/whetzy")
        request, timeout = self.seen[0]
        body = json.loads(request.data.decode("utf-8"))
        self.assertEqual("POST", request.get_method())
        self.assertEqual(
            "https://api.github.com/app/installations/12345/access_tokens",
            request.full_url,
        )
        self.assertEqual("Bearer synthetic.app.jwt", request.get_header("Authorization"))
        self.assertEqual("2026-03-10", request.get_header("X-github-api-version"))
        self.assertEqual(["whetzy"], body["repositories"])
        self.assertEqual(
            {"contents": "read", "metadata": "read"},
            body["permissions"],
        )
        self.assertEqual(7, timeout)
        self.assertIsInstance(credential, GitHubReadOnlyCredential)
        self.assertEqual("Neopram/whetzy", credential.repository)
        self.assertEqual(("contents:read", "metadata:read"), credential.permissions)
        self.assertEqual(self.payload["token"], credential.token)
        self.assertNotIn(self.payload["token"], credential.credential_id)

    def test_token_is_cached_in_memory_until_near_expiry(self):
        first = self.provider.get_read_only_credential(repository="Neopram/whetzy")
        second = self.provider.get_read_only_credential(repository="Neopram/whetzy")
        self.assertEqual(first, second)
        self.assertEqual(1, len(self.seen))
        # _create_app_jwt is intentionally stubbed in setUp, so the vault is
        # not read by this cache-focused test. The one-request assertion above
        # verifies token caching without coupling it to JWT signing.
        self.assertEqual([], self.secret_manager.reads)

    def test_explicit_cache_clear_discards_token_and_forces_new_request(self):
        first = self.provider.get_read_only_credential(repository="Neopram/whetzy")
        self.assertTrue(self.provider.clear_cached_credential())
        self.assertFalse(self.provider.clear_cached_credential())
        second = self.provider.get_read_only_credential(repository="Neopram/whetzy")
        self.assertEqual(first.token, second.token)
        self.assertEqual(2, len(self.seen))

    def test_other_repository_is_denied_before_secret_or_network_access(self):
        with self.assertRaises(WhetzySourceReadDenied):
            self.provider.get_read_only_credential(repository="another/repo")
        self.assertEqual([], self.secret_manager.reads)
        self.assertEqual([], self.seen)

    def test_additional_permission_is_denied(self):
        self.payload["permissions"]["issues"] = "read"
        with self.assertRaises(WhetzySourceReadDenied):
            self.provider.get_read_only_credential(repository="Neopram/whetzy")

    def test_write_permission_is_denied(self):
        self.payload["permissions"]["contents"] = "write"
        with self.assertRaises(WhetzySourceReadDenied):
            self.provider.get_read_only_credential(repository="Neopram/whetzy")

    def test_multiple_or_unconfirmed_repositories_are_denied(self):
        self.payload["repositories"].append(
            {"id": 124, "name": "another", "full_name": "Neopram/another"}
        )
        with self.assertRaises(WhetzySourceReadDenied):
            self.provider.get_read_only_credential(repository="Neopram/whetzy")

    def test_wrong_repository_in_token_response_is_denied(self):
        self.payload["repositories"][0]["full_name"] = "OtherOwner/whetzy"
        with self.assertRaises(WhetzySourceReadDenied):
            self.provider.get_read_only_credential(repository="Neopram/whetzy")

    def test_expired_or_excessive_lifetime_token_is_denied(self):
        self.payload["expires_at"] = (self.now - timedelta(seconds=1)).isoformat()
        with self.assertRaises(WhetzySourceReadDenied):
            self.provider.get_read_only_credential(repository="Neopram/whetzy")
        self.payload["expires_at"] = (self.now + timedelta(hours=2)).isoformat()
        with self.assertRaises(WhetzySourceReadDenied):
            self.provider.get_read_only_credential(repository="Neopram/whetzy")

    def test_cross_origin_redirect_is_denied(self):
        def opener(request, timeout):
            return FakeResponse(
                self.payload,
                url="https://attacker.example/app/installations/12345/access_tokens",
            )
        provider = GitHubAppInstallationTokenProvider(
            secret_manager=self.secret_manager,
            app_client_id="Iv1.synthetic-client-id",
            installation_id=12345,
            private_key_secret_id="whetzy-github-app-private-key",
            opener=opener,
            clock=self.clock,
        )
        provider._create_app_jwt = lambda: "synthetic.app.jwt"
        with self.assertRaises(WhetzySourceReadDenied):
            provider.get_read_only_credential(repository="Neopram/whetzy")

    def test_invalid_key_material_fails_closed_before_network(self):
        provider = GitHubAppInstallationTokenProvider(
            secret_manager=FakeSecretManager(b"not-a-private-key"),
            app_client_id="Iv1.synthetic-client-id",
            installation_id=12345,
            private_key_secret_id="whetzy-github-app-private-key",
            opener=lambda *args, **kwargs: self.fail("network must not be called"),
            clock=self.clock,
        )
        with self.assertRaises(WhetzySourceReadDenied):
            provider._create_app_jwt()


    def test_missing_vault_secret_fails_closed_before_network(self):
        class MissingSecretManager:
            def get_secret(self, secret_id):
                raise KeyError(secret_id)
        provider = GitHubAppInstallationTokenProvider(
            secret_manager=MissingSecretManager(),
            app_client_id="Iv1.synthetic-client-id",
            installation_id=12345,
            private_key_secret_id="whetzy-github-app-private-key",
            opener=lambda *args, **kwargs: self.fail("network must not be called"),
            clock=self.clock,
        )
        with self.assertRaises(WhetzySourceReadDenied):
            provider._create_app_jwt()

    def test_app_jwt_is_rs256_and_short_lived_when_cryptography_is_available(self):
        try:
            from cryptography.hazmat.primitives import hashes, serialization
            from cryptography.hazmat.primitives.asymmetric import padding, rsa
        except ImportError:
            self.skipTest("cryptography optional dependency is not installed")
        private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
        provider = GitHubAppInstallationTokenProvider(
            secret_manager=FakeSecretManager(pem),
            app_client_id="Iv1.synthetic-client-id",
            installation_id=12345,
            private_key_secret_id="whetzy-github-app-private-key",
            opener=lambda *args, **kwargs: self.fail("JWT creation must not request a token"),
            clock=self.clock,
        )
        token = provider._create_app_jwt()
        header_part, payload_part, signature_part = token.split(".")
        header = json.loads(base64.urlsafe_b64decode(header_part + "=" * (-len(header_part) % 4)))
        claims = json.loads(base64.urlsafe_b64decode(payload_part + "=" * (-len(payload_part) % 4)))
        self.assertEqual("RS256", header["alg"])
        self.assertEqual("Iv1.synthetic-client-id", claims["iss"])
        self.assertEqual(600, claims["exp"] - claims["iat"])
        signing_input = f"{header_part}.{payload_part}".encode("ascii")
        signature = base64.urlsafe_b64decode(signature_part + "=" * (-len(signature_part) % 4))
        private_key.public_key().verify(
            signature, signing_input, padding.PKCS1v15(), hashes.SHA256()
        )


if __name__ == "__main__":
    unittest.main()
