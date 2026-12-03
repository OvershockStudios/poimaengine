"""Read the current discovery revision from the native world schema."""
# SPDX-License-Identifier: Apache-2.0
from pathlib import Path
import re

_SOURCE = Path(__file__).resolve().parents[1] / "src" / "world_schema.hpp"
_REVISION, = re.findall(
    r"^inline constexpr std::uint32_t discovery_revision = ([0-9]+);$",
    _SOURCE.read_text(encoding="utf-8"), re.MULTILINE)
CURRENT_WORLD_SCHEMA_REVISION = int(_REVISION)
