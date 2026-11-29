"""Security contract tests for WI private deployment ingress configuration."""
from __future__ import annotations

import unittest
from types import SimpleNamespace

from wi.mission_control import Handler, is_platform_health_probe, resolve_deployment_network_policy


class PrivateDeploymentPolicyTests(unittest.TestCase):
    def private_env(self):
        return {
            "WI_PRIVATE_DEPLOYMENT": "true",
            "WI_PRIVATE_ALLOWED_HOST": "wi-core.railway.internal:8765",
            "WI_PRIVATE_ALLOWED_ORIGIN": "https://wi-console.example.invalid",
            "WI_OWNER_ACCESS_TOKEN": "owner-bootstrap-" + ("x" * 40),
            "WI_OWNER_SESSION_SECRET": "session-secret-" + ("y" * 40),
        }

    def test_default_policy_remains_loopback_only(self):
        policy = resolve_deployment_network_policy("127.0.0.1", {})
        self.assertFalse(policy["private_deployment_mode"])
        self.assertEqual(policy["private_allowed_host"], "")
        self.assertEqual(policy["private_allowed_origin"], "")
        with self.assertRaisesRegex(ValueError, "loopback"):
            resolve_deployment_network_policy("0.0.0.0", {})

    def test_private_mode_requires_exact_host_origin_and_owner_secrets(self):
        policy = resolve_deployment_network_policy("0.0.0.0", self.private_env())
        self.assertTrue(policy["private_deployment_mode"])
        self.assertEqual(policy["private_access_mode"], "PRIVATE_GATEWAY")
        self.assertEqual(policy["private_allowed_host"], "wi-core.railway.internal:8765")
        self.assertEqual(policy["private_allowed_origin"], "https://wi-console.example.invalid")

    def test_private_mode_rejects_missing_or_weak_bootstrap_secrets(self):
        env = self.private_env()
        env["WI_OWNER_ACCESS_TOKEN"] = "short"
        with self.assertRaisesRegex(ValueError, "WI_OWNER_ACCESS_TOKEN"):
            resolve_deployment_network_policy("0.0.0.0", env)
        env = self.private_env()
        env["WI_OWNER_SESSION_SECRET"] = ""
        with self.assertRaisesRegex(ValueError, "WI_OWNER_SESSION_SECRET"):
            resolve_deployment_network_policy("0.0.0.0", env)

    def test_private_mode_rejects_non_https_or_non_origin_values(self):
        for origin in (
            "http://wi-console.example.invalid",
            "https://wi-console.example.invalid/path",
            "https://wi-console.example.invalid?debug=1",
            "https://localhost",
            "",
        ):
            env = self.private_env()
            env["WI_PRIVATE_ALLOWED_ORIGIN"] = origin
            with self.subTest(origin=origin):
                with self.assertRaises(ValueError):
                    resolve_deployment_network_policy("0.0.0.0", env)

    def test_private_mode_rejects_loopback_or_ambiguous_upstream_hosts(self):
        for host in ("localhost:8765", "127.0.0.1:8765", "wi-core.railway.internal/path",
                     "wi-core.railway.internal:bad", ""):
            env = self.private_env()
            env["WI_PRIVATE_ALLOWED_HOST"] = host
            with self.subTest(host=host):
                with self.assertRaises(ValueError):
                    resolve_deployment_network_policy("0.0.0.0", env)

    def local_tunnel_env(self):
        return {
            "WI_LOCAL_TUNNEL_MODE": "true",
            "WI_PRIVATE_ALLOWED_HOST": "127.0.0.1:8765",
            "WI_PRIVATE_ALLOWED_ORIGIN": "https://wi-console.whetzy.com",
            "WI_OWNER_ACCESS_TOKEN": "owner-bootstrap-" + ("x" * 40),
            "WI_OWNER_SESSION_SECRET": "session-secret-" + ("y" * 40),
        }

    def test_local_tunnel_mode_keeps_the_origin_bound_to_loopback(self):
        policy = resolve_deployment_network_policy(
            "127.0.0.1", self.local_tunnel_env(), port=8765
        )
        self.assertTrue(policy["private_deployment_mode"])
        self.assertEqual(policy["private_access_mode"], "LOCAL_TRUSTED_TUNNEL")
        self.assertEqual(policy["private_allowed_host"], "127.0.0.1:8765")
        self.assertEqual(policy["private_allowed_origin"], "https://wi-console.whetzy.com")

    def test_local_tunnel_mode_rejects_non_loopback_bind_and_upstream_host(self):
        env = self.local_tunnel_env()
        with self.assertRaisesRegex(ValueError, "127.0.0.1"):
            resolve_deployment_network_policy("0.0.0.0", env, port=8765)
        with self.assertRaisesRegex(ValueError, "127.0.0.1"):
            resolve_deployment_network_policy("localhost", env, port=8765)
        for host in ("wi-core.railway.internal:8765", "localhost:8765", "127.0.0.1:8764"):
            env = self.local_tunnel_env()
            env["WI_PRIVATE_ALLOWED_HOST"] = host
            with self.subTest(host=host):
                with self.assertRaises(ValueError):
                    resolve_deployment_network_policy("127.0.0.1", env, port=8765)

    def test_local_tunnel_mode_requires_exact_https_origin_and_owner_secrets(self):
        for origin in (
            "http://wi-console.whetzy.com",
            "https://wi-console.whetzy.com/path",
            "https://localhost",
            "",
        ):
            env = self.local_tunnel_env()
            env["WI_PRIVATE_ALLOWED_ORIGIN"] = origin
            with self.subTest(origin=origin):
                with self.assertRaises(ValueError):
                    resolve_deployment_network_policy("127.0.0.1", env, port=8765)
        env = self.local_tunnel_env()
        env["WI_OWNER_SESSION_SECRET"] = "short"
        with self.assertRaisesRegex(ValueError, "WI_OWNER_SESSION_SECRET"):
            resolve_deployment_network_policy("127.0.0.1", env, port=8765)

    def test_local_tunnel_mode_cannot_be_combined_with_remote_private_mode(self):
        env = self.local_tunnel_env()
        env["WI_PRIVATE_DEPLOYMENT"] = "true"
        with self.assertRaisesRegex(ValueError, "cannot both"):
            resolve_deployment_network_policy("127.0.0.1", env, port=8765)

    def test_only_private_gateway_health_probe_can_bypass_host_gate(self):
        gateway = SimpleNamespace(private_access_mode="PRIVATE_GATEWAY")
        local_tunnel = SimpleNamespace(private_access_mode="LOCAL_TRUSTED_TUNNEL")
        self.assertTrue(is_platform_health_probe(gateway, "/api/health"))
        self.assertFalse(is_platform_health_probe(local_tunnel, "/api/health"))
        self.assertFalse(is_platform_health_probe(gateway, "/api/events"))

    def make_handler(self, host, origin=""):
        server = SimpleNamespace(
            private_deployment_mode=True,
            private_allowed_host="wi-core.railway.internal:8765",
            private_allowed_origin="https://wi-console.example.invalid",
        )
        return SimpleNamespace(
            headers={"Host": host, "Origin": origin},
            server=server,
        )

    def test_private_host_is_exact_and_case_insensitive(self):
        self.assertTrue(Handler._host_allowed(self.make_handler("wi-core.railway.internal:8765")))
        self.assertTrue(Handler._host_allowed(self.make_handler("WI-CORE.RAILWAY.INTERNAL:8765")))
        self.assertFalse(Handler._host_allowed(self.make_handler("attacker.example")))
        self.assertFalse(Handler._host_allowed(self.make_handler("wi-core.railway.internal")))

    def test_local_tunnel_host_and_origin_are_exact(self):
        server = SimpleNamespace(
            private_deployment_mode=True,
            private_allowed_host="127.0.0.1:8765",
            private_allowed_origin="https://wi-console.whetzy.com",
        )
        accepted = SimpleNamespace(
            headers={"Host": "127.0.0.1:8765", "Origin": "https://wi-console.whetzy.com"},
            server=server,
        )
        wrong_host = SimpleNamespace(
            headers={"Host": "attacker.example", "Origin": "https://wi-console.whetzy.com"},
            server=server,
        )
        wrong_origin = SimpleNamespace(
            headers={"Host": "127.0.0.1:8765", "Origin": "https://attacker.example"},
            server=server,
        )
        self.assertTrue(Handler._host_allowed(accepted))
        self.assertTrue(Handler._origin_allowed(accepted))
        self.assertFalse(Handler._host_allowed(wrong_host))
        self.assertFalse(Handler._origin_allowed(wrong_origin))

    def test_private_post_origin_is_exact_https_origin(self):
        good = self.make_handler(
            "wi-core.railway.internal:8765",
            "https://wi-console.example.invalid",
        )
        bad_host = self.make_handler(
            "wi-core.railway.internal:8765",
            "https://attacker.example",
        )
        http_origin = self.make_handler(
            "wi-core.railway.internal:8765",
            "http://wi-console.example.invalid",
        )
        with_path = self.make_handler(
            "wi-core.railway.internal:8765",
            "https://wi-console.example.invalid/path",
        )
        self.assertTrue(Handler._origin_allowed(good))
        self.assertFalse(Handler._origin_allowed(bad_host))
        self.assertFalse(Handler._origin_allowed(http_origin))
        self.assertFalse(Handler._origin_allowed(with_path))


if __name__ == "__main__":
    unittest.main()
