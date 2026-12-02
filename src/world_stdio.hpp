// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <string>

namespace poima {
class WorldSession;
struct Reply;
// Pump one already prepared owner through the existing bounded NDJSON framing.
// EOF or session.close ends this dedicated lifetime; no endpoint/player pump.
int run_world_stdio(WorldSession& session);
// Inspect catalog metadata with no mutable world session or writer lock.
Reply run_asset_catalog_query(const std::string& utf8_path);
}
