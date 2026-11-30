"""The identity API refuses changes the next start would refuse (shared one-byte key prefix).

Before this check, a companion whose key prefix clashed with another was saved,
failed to activate ("restart required"), and the next restart refused the whole
config: the repeater stayed down until the entry was removed by hand.
"""

import copy
from unittest.mock import Mock

import cherrypy
import pytest
from openhop_core import LocalIdentity

from repeater.main import RepeaterDaemon
from repeater.web.api_endpoints import APIEndpoints

EXISTING_KEY = "12" * 32


def _prefix(seed_hex: str) -> int:
    return LocalIdentity(seed=bytes.fromhex(seed_hex)).get_public_key()[0]


def _key_with_prefix(prefix: int, unlike: str) -> str:
    for i in range(1, 5000):
        candidate = f"{i:064x}"
        if candidate != unlike and _prefix(candidate) == prefix:
            return candidate
    raise AssertionError("no colliding key found")


def _key_without_prefix(prefix: int) -> str:
    for i in range(1, 5000):
        candidate = f"{i:064x}"
        if _prefix(candidate) != prefix:
            return candidate
    raise AssertionError("no free key found")


@pytest.fixture
def config():
    return {
        "repeater": {"node_name": "test"},
        "radios": [{"radio_id": "a"}],
        "identities": {
            "companions": [
                {"name": "Bot", "identity_key": EXISTING_KEY, "settings": {"home_radio_id": "a"}}
            ]
        },
    }


def api_for(config, monkeypatch, method, data):
    daemon = RepeaterDaemon.__new__(RepeaterDaemon)
    daemon.config = config
    daemon.local_identity = None
    api = APIEndpoints.__new__(APIEndpoints)
    api.config = config
    api._config_path = "/tmp/fixture-config"
    api._set_cors_headers = Mock()
    api.config_manager = Mock()
    api.config_manager.save_to_file.return_value = True
    api.daemon_instance = daemon
    api.event_loop = None
    monkeypatch.setattr(cherrypy.request, "method", method)
    monkeypatch.setattr(cherrypy.request, "json", data, raising=False)
    return api


def test_create_companion_with_clashing_prefix_is_refused_before_saving(config, monkeypatch):
    clash = _key_with_prefix(_prefix(EXISTING_KEY), EXISTING_KEY)
    before = copy.deepcopy(config)
    api = api_for(
        config,
        monkeypatch,
        "POST",
        {
            "name": "LA",
            "type": "companion",
            "identity_key": clash,
            "settings": {"home_radio_id": "a"},
        },
    )

    result = api.create_identity()

    assert not result["success"]
    assert "unique one-byte public-key prefixes" in str(result) and "No change was made" in str(
        result
    )
    assert config == before
    api.config_manager.save_to_file.assert_not_called()


def test_generated_key_is_replaced_when_its_prefix_clashes(config, monkeypatch):
    clash = _key_with_prefix(_prefix(EXISTING_KEY), EXISTING_KEY)
    free = _key_without_prefix(_prefix(EXISTING_KEY))
    keys = iter([clash, free])
    monkeypatch.setattr(
        "repeater.keygen.generate_meshcore_keypair",
        lambda: (b"", bytes.fromhex(next(keys)) + bytes(32)),
    )
    api = api_for(
        config,
        monkeypatch,
        "POST",
        {"name": "LA", "type": "companion", "settings": {"home_radio_id": "a"}},
    )

    result = api.create_identity()

    assert result["success"], result
    assert config["identities"]["companions"][-1]["identity_key"] == free
    api.config_manager.save_to_file.assert_called_once()


def test_update_to_a_clashing_key_is_refused(config, monkeypatch):
    other = _key_without_prefix(_prefix(EXISTING_KEY))
    config["identities"]["companions"].append(
        {"name": "Second", "identity_key": other, "settings": {"home_radio_id": "a"}}
    )
    clash = _key_with_prefix(_prefix(EXISTING_KEY), EXISTING_KEY)
    before = copy.deepcopy(config)
    api = api_for(
        config, monkeypatch, "PUT", {"name": "Second", "type": "companion", "identity_key": clash}
    )

    result = api.update_identity()

    assert not result["success"]
    assert config == before
    api.config_manager.save_to_file.assert_not_called()


def test_identity_config_error_matches_the_boot_check(config):
    daemon = RepeaterDaemon.__new__(RepeaterDaemon)
    daemon.config = config
    daemon.local_identity = None
    assert daemon.identity_config_error(config) is None
    bad = copy.deepcopy(config)
    bad["identities"]["companions"].append(
        {"name": "LA", "identity_key": _key_with_prefix(_prefix(EXISTING_KEY), EXISTING_KEY)}
    )
    assert "conflicts with 'companion:Bot'" in daemon.identity_config_error(bad)
