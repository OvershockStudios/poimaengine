# Author water, reservoirs and spillways

[Task playbooks](../PLAYBOOKS.md)

## Choose a discipline

| Task | Start with | Check in the game |
| --- | --- | --- |
| Follow a changing water level from C# | [Filling Habitat](../../examples/filling-habitat/README.md) | Compare the gameplay sample with the committed water column, then restore while the basin fills. |
| Route a character around a flooded crossing | [Detour route trial](../../examples/filling-habitat/README.md#detour-route-trial) | Sample the interior of the ford, follow a complete bank route, and check that a disconnected landing leaves the character at the fork. |
| Steer wildlife through a surveyed basin | [Underwater School](../../examples/underwater-school/README.md) | Check separation, coordinated turns at walls, depth clearance and restoration during a turn. |
| Splash where rain hits water | [Water contacts](../PARTICLES.md#splash-on-the-water-surface) | Match the impact to the committed water crossing. Verify cover and a rendered splash after save restoration. |
| Float an authored prop | [Water buoyancy](../SHALLOW_WATER.md#float-a-dynamic-box) | Compare mass, displaced volume and lift, then verify float height, shoreline torque and save continuation. |
| Carry a prop through a current | [Water currents](../SHALLOW_WATER.md#carry-floating-objects-with-a-current) | Compare signed face discharge with the prop's observed drift. Close a gate, check the water ledger, and reopen a save. |
| Leave a wake behind a float | [Water wakes](../SHALLOW_WATER.md#leave-wakes-behind-floating-props) | Match the crest in the rendered surface, water segment query and restored save. Check propagation on both sides of a gate. |
| Push water out of a compartment with a prop | [Body displacement](../SHALLOW_WATER.md#let-props-push-water-into-adjacent-cells) | Check the occupied cell, gate discharge, receiving waterline and liquid-volume ledger. Remove the prop and replay from a save. |
| Fill or drain a basin through gated reservoirs | [Connected reservoirs](../SHALLOW_WATER.md#fill-and-drain-connected-reservoirs) | Compare tank stages, signed discharges, terrain waterline and combined volume across a saved replay. |
| Carry and pour water with an item | [Water Carry](../../examples/water-carry/README.md) | Save mid-trip and resume in a fresh process. Check the held item, all reservoir volumes, and the remainder when the receiving vessel fills. |
| Put liquid inside a tank | [Placed reservoirs](../SHALLOW_WATER.md#place-a-reservoir-in-the-world) | Probe the tank waterline, listener and buoyancy together, then compare phases in a saved Vulkan replay. |
| Spill water from a cistern into a lower basin | [Overflow weirs](../SHALLOW_WATER.md#spill-over-a-reservoir-crest) | Observe discharge above the crest, the rising receiver, and the combined ledger after restoring a save. |
| Create spray that follows a sluice or overflow | [Flow-driven particles](../PARTICLES.md#drive-spray-from-committed-water-flow) | Compare committed port volume, queued births, live droplets and the saved fractional phase. |
| Layer breakup and mist at a landing | [Spillway spray recipe](../../examples/vfx/README.md#spillway-landing-spray) | Bind the layers to the existing port, then compare a held view at open, drained, and reopened stages. |
| Render a continuous spillway or tank overflow | [Falling water sheets](../SHALLOW_WATER.md#render-a-falling-water-sheet) | Compare a same-tick control, the port discharge, the visible depth and the restored sheet. |
| Show entrained bubbles within a falling sheet | [Sheet aeration](../SHALLOW_WATER.md#aerate-a-falling-water-sheet) | Compare clear and aerated captures at the same tick, with unchanged opaque depth, spray and water volume. |
| Leave a foam patch where a spillway lands | [Impact foam](../SHALLOW_WATER.md#leave-foam-in-the-receiving-pool) | Observe the center and fringe while the water is flowing, after closure and after decay. Restore a closed-gate save. |
| Make a spillway, sluice or pipe sound follow its flow | [Water-driven audio](../AUDIO_EVENTS.md#drive-an-emitter-with-water-flow) | Compare signed port discharge, the gain target and a continuous recording across gate closure and restoration. |
| Shape a local water surface | [Water regions and ripples](../SHALLOW_WATER.md#author-surface-ripples) | Verify water levels and terrain collision, then compare the visible normals at the same tick after restoring a save. |
| Light water with underwater sun shafts | [Sun shafts](../SHALLOW_WATER.md#let-sunlight-shaft-through-water) | Compare clear and shadowed views at the same tick, and check that dry pixels and opaque depth stay exact. |
| Reflect the sunset on a lake or sea | [Clear-sky reflection](../SHALLOW_WATER.md#reflect-the-changing-clear-sky) | Hold the camera and sky brightness fixed. Move the sun to the opposite azimuth and compare the reflected light on smooth and rough water. |

## Continue an existing project

| Task | Guide and prerequisites | Check the result |
| --- | --- | --- |
| Flood a terrain basin through a sluice | [Terrain-bound water](../SHALLOW_WATER.md#author-a-terrain-bound-region) | Compare dry and opened cells, check the volume, then repeat the release from a fresh save load and verify the relocated game. |
