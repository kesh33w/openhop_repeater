"""Companion raw RX log (0x88): one frame per transmission, not per antenna.

Two radios on one network hear the same transmission, and a TX-group leg is
heard by its sibling radio. Apps count every 0x88 frame as a repeat, so each
companion gets byte-identical frames once within the dedupe window.
"""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from repeater.companion.utils import COMPANION_RX_LOG_DEDUPE_SECONDS, RecentFrames
from repeater.main import RepeaterDaemon


def _daemon(*servers):
    daemon = object.__new__(RepeaterDaemon)
    daemon.companion_frame_servers = list(servers)
    return daemon


def _server(companion_hash):
    # No bridge: legacy unfiltered companion (receives from every radio).
    return SimpleNamespace(bridge=None, companion_hash=companion_hash, push_rx_raw=Mock())


@pytest.mark.asyncio
async def test_same_frame_from_two_antennas_is_logged_once():
    fs = _server("0x10")
    daemon = _daemon(fs)
    await daemon._on_raw_rx_for_companions(b"repeat", -80, 6.0, rx_radio_id="g3909")
    await daemon._on_raw_rx_for_companions(b"repeat", -95, 2.0, rx_radio_id="rak909")
    fs.push_rx_raw.assert_called_once_with(6.0, -80, b"repeat")


@pytest.mark.asyncio
async def test_different_paths_are_separate_repeats():
    fs = _server("0x10")
    daemon = _daemon(fs)
    await daemon._on_raw_rx_for_companions(b"via-33", -80, 6.0, rx_radio_id="g3909")
    await daemon._on_raw_rx_for_companions(b"via-94", -80, 6.0, rx_radio_id="g3909")
    assert fs.push_rx_raw.call_count == 2


@pytest.mark.asyncio
async def test_each_companion_gets_its_own_copy():
    a, b = _server("0x10"), _server("0x20")
    daemon = _daemon(a, b)
    for rid in ("g3909", "rak909"):
        await daemon._on_raw_rx_for_companions(b"repeat", -80, 6.0, rx_radio_id=rid)
    a.push_rx_raw.assert_called_once()
    b.push_rx_raw.assert_called_once()


@pytest.mark.asyncio
async def test_excluded_companion_does_not_use_up_its_sighting():
    # The originating companion never hears its own local TX echo, but a later
    # over-the-air copy of the same bytes still reaches it once.
    fs = _server("0x10")
    daemon = _daemon(fs)
    await daemon._on_raw_rx_for_companions(b"own", 0, 0.0, exclude_hash="0x10")
    fs.push_rx_raw.assert_not_called()
    await daemon._on_raw_rx_for_companions(b"own", -70, 4.0, rx_radio_id="g3909")
    fs.push_rx_raw.assert_called_once()


def test_recent_frames_window_and_bound():
    seen = RecentFrames(window_seconds=COMPANION_RX_LOG_DEDUPE_SECONDS, max_entries=3)
    assert seen.first_sighting("a", 0.0)
    assert not seen.first_sighting("a", COMPANION_RX_LOG_DEDUPE_SECONDS - 0.1)
    assert seen.first_sighting("a", COMPANION_RX_LOG_DEDUPE_SECONDS + 0.1)
    # The bound evicts the oldest entry even inside the window.
    for key in ("b", "c", "d"):
        assert seen.first_sighting(key, 20.0)
    assert len(seen._seen) == 3
    assert seen.first_sighting("a", 20.0)
