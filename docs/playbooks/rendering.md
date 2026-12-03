# Author lighting, effects and materials

[Task playbooks](../PLAYBOOKS.md)

To adopt scalar edits in a live session, see [change a running material](live-material.md).

For rain, see [terrain and weather](terrain-weather.md#choose-a-discipline).
For water impacts and spillway spray, see [water](water.md#choose-a-discipline).

## Choose a discipline

| Task | Start with | Check in the game |
| --- | --- | --- |
| Effects and lighting | [Render diagnostics](../RENDER_DIAGNOSTICS.md), then the supported effect or light guide | Capture the effect with its trigger visible. Check repeated execution, depth, readability and the cost at the relevant quality tier. |
| Bake bounced light from imported room geometry | [Windows room baker](../WINDOWS_ROOM_IRRADIANCE.md) | Sample the lit room and its shaded neighbor. Verify that turning the source away or placing a blocker changes the intended receiver before applying the bake. |
| Reduce shimmer on detailed materials | [Normal-map filtering](../MATERIAL_AUTHORING.md#reduce-shimmer-from-fine-normal-map-detail) | Compare matched camera positions with the original and cooked normal maps. Verify the effective binding, stable normals and relocated export. |
| Emit attached or detached particles | [Scene particles](../PARTICLES.md) | Compare source pose and live trajectories at committed ticks. Check named bursts, expiry and fresh save continuation, then capture the visible effect in the exported game. |
| Compose a layered effect | [Layered effects authoring](../../packages/vfx/README.md) | Preview the placed entities or spawn template, then measure attached and detached layers through the trigger, fades, and a restored save. |
| Leave a trail behind a moving attachment | [World-space ribbon trails](../PARTICLES.md#draw-a-moving-beacons-ribbon) | Turn a corner, teleport, then remove the emitter. Check that old points stay in place, the teleport leaves a gap and the remaining strip fades out. |
| Leave a mark on a surface | [Persistent surface marks](../SURFACE_MARKS.md) | Guard the intended first ray hit, inspect its receiver-local frame, and compare the marked surface after motion and save restoration. |
| Leave footprints with an imported character | [Planted footprints](../SURFACE_MARKS.md#place-footprints-from-planted-feet) | Compare new prints with solved contact and heading, then move the support and reopen a save. |
| Push detached particles in changing weather | [Particle wind response](../PARTICLES.md#carry-weather-wind-into-detached-particles) | Sample both wind axes and follow existing burst and flow cohorts through a reversal, calm, and a cold load. |
| Switch a continuous spray during play | [Particle emission toggle](../PARTICLES.md#switch-a-continuous-spray-during-play) | Bind a named action. Verify paused and resumed birth counts while an older cohort continues through source motion and a cold load. |
| Stop drops, sparks or debris at a surface | [Particle surface contacts](../PARTICLES.md#stop-particles-at-surfaces) | Compare a claimed contact with the surface and the next rendered frame. Move the cover and continue from a save. |
| Leave residue where particles hit | [Particle impact marks](../PARTICLES.md#place-a-timed-mark-from-the-same-impact) | Find the contact receipt’s mark ID on the struck receiver, move the receiver, and check that the mark follows it until expiry. |
| Make rain splash or sparks scatter on contact | [Contact bursts](../PARTICLES.md#spawn-a-burst-at-contact) and [surface routing](../PARTICLES.md#vary-a-burst-by-surface) | Inspect the hit, selected emitter and sprite motion. Reopen a save and compare the continuation. |
| Compare highlight roll-off and scene contrast | [Tone mapping](../HDR_COMPOSITION.md#choose-a-tone-mapper) | Capture the same tick and exposure in each mode. Compare displayed color with matching upstream HDR probes. |
| Keep bounced light inside a given room | [Courtyard bake comparison](../DIFFUSE_BOUNCE.md#compare-a-bake-in-the-courtyard) | At fixed exposure, measure a lit patch and an occluded patch. Use the second patch to detect a volume that extends too far. |
| Ground small sunlit detail | [Screen-space contact shadows](../SHADOWS.md#ground-small-casters-with-screen-space-shadows) | Capture one camera pose with and without the effect. Inspect directly lit contacts and compare unrelated light and depth samples. |
| Carry color from lit geometry into a room | [Local diffuse bounce](../DIFFUSE_BOUNCE.md) | Compare raw and composed HDR at a receiver, with the donor lit and dark. Check the camera path and GPU time in the target scene. |

## Start with a complete example

| Result | Guide | Prerequisites | Completion check |
| --- | --- | --- | --- |
| Add sky illumination and roughness-dependent reflections | [Environment IBL](../ENVIRONMENT_IBL.md) | Engine 0.0.217/schema 121, enabled procedural sky; appearance needs Windows Vulkan and floating-point linear sampling. | Inspect optional authored presence, capture diffuse/specular response and inspect cached generation/release diagnostics. Local geometry GI and continuous animated updates remain separate. |
| Add ground haze and lit beams | [Height fog](../HEIGHT_FOG.md) | Windows Vulkan color at one sample. Choose up to two authored spotlights. | Capture near and far surfaces at one camera pose. Compare raw and resolved HDR and check that nearby occluders shadow the beam. |
| Author a blockout and capture its appearance | [Courtyard scene](../SCENE_CAPTURE.md#try-the-example) | Native authoring executable and new world path; capture additionally needs a Windows Vulkan renderer, display and supported hardware | Inspect the transaction result and capture metadata, then view the saved image. Linux authoring-only builds can create the scene but cannot capture it. |

## Continue an existing project

| Task | Guide and prerequisites | Check the result |
| --- | --- | --- |
| Bake and apply a procedural material | [Procedural materials](../PROCEDURAL_MATERIALS.md#generate-inspect-and-apply) and [original recipes](../../examples/materials/README.md); writable world, supported recipe and target geometry with suitable UVs/tangents | Poll the actual terminal job result, apply returned bindings through a guarded transaction and inspect the effective material. Observe a render when checking appearance. |
| Configure directional contact hardening | [Directional shadows](../SHADOWS.md#directional-contact-hardening); native 0.0.216/schema 120, a shadowed directional light and Vulkan capture/player support | Clone complete Light/Environment components, select `pcss_directional` and optionally set the emitter diameter. Inspect effective diagnostics and a capture; compare frame cost and respect the resolution floor, bounded radius and local-light fallback. |
| Cut out a textured surface | [Alpha-masked materials](../MATERIAL_ALPHA.md) and [material bindings](../MATERIAL_AUTHORING.md); 0.0.209 or newer, a PBR drawable and suitable UVs for texture alpha | Inspect mode, opacity and cutoff; verify background visibility and matching shadow holes. Use geometric openings for collision. Live adoption additionally needs the running material guards. |
