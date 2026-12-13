"""Shared test configuration for the offline suite.

The device client is placed on ``sys.path`` as a top-level ``ams`` package rather than being
reached through ``custom_components.triad_ams``. That is not a shortcut: importing the parent
package would execute ``custom_components/triad_ams/__init__.py``, which imports Home Assistant
and therefore cannot run on Windows (``homeassistant.runner`` imports POSIX-only ``fcntl``).

Importing ``ams`` directly is what lets this suite run on the development box, and it
structurally enforces that the client has no Home Assistant imports -- if one is ever added,
these tests stop collecting rather than passing on a technicality.

Tests that genuinely need Home Assistant live in ``tests/ha/`` and run in CI only.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parents[1]
_COMPONENT = _REPO_ROOT / "custom_components" / "triad_ams"

# Appended, not put first: the standard library and installed packages must win over any file in
# these folders, or a new one there could load itself into a guard's process. The guards run with
# -P and --import-mode=importlib, which put nothing on sys.path, so the repository root is added
# here for the diagnostics guard's ``custom_components`` and ``tests`` imports.
for _folder in (_COMPONENT, _REPO_ROOT):
    if str(_folder) not in sys.path:
        sys.path.append(str(_folder))

#: Skip the Home Assistant suite wherever Home Assistant cannot be imported, rather than letting
#: it fail collection. Detected rather than keyed to the platform: what matters is whether the
#: dependency is installed, and a Linux box without it should skip for the same reason a Windows
#: one does. On CI, where it IS installed, nothing is skipped.
#
#: The whole directory is ignored, not a glob of its files: ``tests/ha/conftest.py`` declares the
#: ``pytest_homeassistant_custom_component`` plugin, and pytest loads a conftest before it applies
#: any file-level ignore. Ignoring the directory stops it descending at all.
if importlib.util.find_spec("homeassistant") is None:
    collect_ignore = ["ha"]


@pytest.fixture(autouse=True)
def _sockets_for_enable_socket_tests(request: pytest.FixtureRequest) -> None:
    """Let a test marked ``enable_socket`` open its loopback sockets, whatever the hook order.

    pytest-homeassistant-custom-component blocks sockets in its own ``pytest_runtest_setup``.
    The marker alone only works if pytest-socket's hook runs after that one, and nothing fixes
    the order: with 0.13.375 (pytest-socket 0.8.1) it didn't, and every marked test was blocked.
    Fixtures are set up by pytest's own setup hook, which runs after both plugins' hooks, so
    requesting ``socket_enabled`` from here always comes last. Where the pytest-socket plugin
    (registered as ``socket``) isn't loaded, as on the Windows development box, nothing blocks
    sockets and this does nothing.
    """
    marked = request.node.get_closest_marker("enable_socket") is not None
    if marked and request.config.pluginmanager.has_plugin("socket"):
        request.getfixturevalue("socket_enabled")
