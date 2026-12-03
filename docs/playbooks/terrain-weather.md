# Author terrain, foliage and weather

[Task playbooks](../PLAYBOOKS.md)

## Choose a discipline

| Task | Start with | Check in the game |
| --- | --- | --- |
| Compact snow under a boot | [Shaped snow soles](../TERRAIN.md#shape-the-sole) | Compare the planted heading, released print, terrain depth, and collision through save restoration. |
| Wet a scene during rain | [Surface wetness](../SURFACE_WETNESS.md) | Check exposed and sheltered materials, then move a wet prop under cover and restore during drying. |
| Show rain around shelter | [Rain particles](../PARTICLES.md#place-a-roof-aware-rain-source) | Follow accepted weather doses, inspect moving cover, and resume falling particles from a save. |

## Check the apparent size of distant details

For a fixed terrain camera, group sampled vertices by tree or other
landmark and run the [camera framing review](character-motion.md#review-player-camera-framing-from-sampled-vertices)
with the capture viewport size. A tree can be inside the frustum and
still span less than a pixel. Compare its projected width and height
with the matching rendered frame before changing the camera or terrain.

## Continue an existing project

| Task | Guide and prerequisites | Check the result |
| --- | --- | --- |
| Cook terrain for a scene | [Terrain authoring](../TERRAIN.md#author-terrain-in-a-world) | Check the heightfield digest, attach the same tile to rendering and collision, and verify the seam in a capture and a raycast. |
| Leave a persistent depression in snow | [Cooked snow tiles](../TERRAIN.md#compact-snow-on-cooked-tiles) and [planted feet](../TERRAIN.md#leave-depressions-with-planted-feet) | Guard a scripted hit or inspect the held and ready phases of a foot release. Compare heights and collision across the seam, then continue from a fresh save load. |
| Place foliage or stones on a terrain patch | [Foliage planning](../FOLIAGE_SCATTER.md#place-foliage-in-a-world) | Review exclusions and ground contact, commit the placements at the reviewed revision, and verify the selected meshes in a relocated export. |
| Check whether a rock, slab or bridge rests on its intended surface | [Placement audit](../PLACEMENT_AUDIT.md) | Sample several local points against the intended colliders, then check the same placement in the player view. |
| Measure how much a height material moves the visible ground above its collider | [Compare rendered depth with collision](../PLACEMENT_AUDIT.md#compare-actual-rendered-depth-with-collision) | Sample a clear view of the terrain and compare its reconstructed height with the native ray hit at the same world X/Z. |
| Diagnose a floating or embedded flat-base prop | [Ground existing static props](../GROUND_PLACEMENTS.md#generate-witness-points-from-a-flat-base) | Review native terrain hits and the proposed vertical shift, then check the committed pose from the player camera. |
| Review an uneven rock against terrain | [Near-base contact witnesses](../GROUND_PLACEMENTS.md#sample-the-near-base-of-an-uneven-rock) | Review where sampled terrain hits are missing or disagree, then confirm the selected pose in the player view. |
| Inspect a dense rock footprint | [Dense near-base review](../GROUND_PLACEMENTS.md#review-dense-near-base-geometry) | Compare the selected terrain hits with the unprobed geometry and inspect any overhang from the player view. |
| Drive spray and foliage with the same gust | [Committed weather wind](../FOLIAGE_SCATTER.md#bend-with-committed-weather-wind) | Compare the committed sample, plant tip and particle positions at matched ticks. Reverse the wind, then replay from a save. |
| Bend foliage in wind or near a character | [Foliage motion](../FOLIAGE_SCATTER.md#bend-foliage-with-wind-and-character-proximity) | Set the mesh-local anchor and check the bend, shadow and reported tip at the same runtime tick. |
| Drive the sun and sky from gameplay time | [Solar lighting](../WEATHER_CYCLE.md#drive-the-sun-and-sky) | Share the weather clock, inspect the committed light and sky, and verify play and save continuation. |
| Render atmospheric daylight, twilight and distance haze | [Atmospheric sky](../ATMOSPHERE_SKY.md) | Inspect the authored profile and compare captures across sun angles, altitude and surface distances. |
| Set up moving cloud cover | [Volumetric clouds](../VOLUMETRIC_CLOUDS.md) | Tune cloud height, coverage and wind, then compare two captures at specific committed world times. |
