"""The diagnostics redaction: a diagnostics download gets pasted into public issue trackers.

This file is a guard. It runs first, alone, in a process of its own, and every file that process
loads is critical (CODEOWNERS): it sets the whole integration up against the simulator, so that
covers its platforms, the simulator and the harness, not only ``diagnostics.py``.
"""

from __future__ import annotations

import json
import re

import pytest
from homeassistant.components.diagnostics import REDACTED
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.triad_ams.diagnostics import async_get_config_entry_diagnostics
from tests.ha.conftest import make_entry
from tests.simulator import AmsSimulator

pytestmark = pytest.mark.enable_socket

GAIN_1 = "number.test_matrix_input_1_gain"


async def _setup(hass: HomeAssistant, sim: AmsSimulator, *, enable: list[str] | None = None):
    entry = make_entry(sim)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    if enable:
        registry = er.async_get(hass)
        for entity_id in enable:
            registry.async_update_entity(entity_id, disabled_by=None)
        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    return entry


class TestDiagnosticsRedaction:
    async def test_no_network_address_appears_anywhere_in_the_download(
        self, hass: HomeAssistant, simulator: AmsSimulator
    ) -> None:
        """The reason this file exists.

        A diagnostics download gets pasted into public issue trackers. Searching the serialised
        blob with a general address pattern -- rather than checking a key, or grepping for the one
        address this test happens to use -- is deliberate: the host could reach the output through
        the entry data, the unique_id, or a field added later, and only a full-text check catches
        the route nobody thought of.
        """
        entry = await _setup(hass, simulator)
        blob = json.dumps(await async_get_config_entry_diagnostics(hass, entry))

        addresses = re.findall(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", blob)
        assert not addresses, f"an address reached the diagnostics: {addresses}"
        assert REDACTED in blob, "nothing was redacted at all"

    async def test_the_port_is_deliberately_not_redacted(
        self, hass: HomeAssistant, simulator: AmsSimulator
    ) -> None:
        """A deliberate exception, asserted so it stays deliberate.

        The port is 52000 on every installation -- it is the documented default and appears
        throughout the public protocol reference, so redacting it protects nothing. A *non*-default
        port, on the other hand, is exactly the sort of thing worth knowing when a connection
        fails, so hiding it would cost real debugging signal for no privacy gain.
        """
        entry = await _setup(hass, simulator)
        diag = await async_get_config_entry_diagnostics(hass, entry)
        assert diag["entry"]["data"]["port"] == simulator.port
        assert diag["entry"]["data"]["host"] == REDACTED

    async def test_it_still_carries_what_explains_behaviour(
        self, hass: HomeAssistant, simulator: AmsSimulator
    ) -> None:
        """Redaction that removed the useful parts would just move the problem."""
        entry = await _setup(hass, simulator)
        diag = await async_get_config_entry_diagnostics(hass, entry)

        assert diag["matrix"]["model"] == "AMS8"
        assert diag["matrix"]["firmware"] == "V1.05.74"
        assert diag["polling"]["active_outputs"] == list(range(1, 9))
        assert diag["state"]["outputs"]["1"]["volume_step"] == 0

    async def test_it_reports_which_poll_tiers_are_live(
        self, hass: HomeAssistant, simulator: AmsSimulator
    ) -> None:
        """Explains both the traffic volume and why a given entity may be unavailable."""
        entry = await _setup(hass, simulator, enable=[GAIN_1])
        diag = await async_get_config_entry_diagnostics(hass, entry)
        assert diag["polling"]["polls_inputs"] is True
        assert diag["polling"]["dsp_outputs"] == []
