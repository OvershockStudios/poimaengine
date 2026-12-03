# Author and verify game audio

[Task playbooks](../PLAYBOOKS.md)

For spillway, sluice or pipe audio, see [water-driven sound](water.md#choose-a-discipline).

## Choose a discipline

| Task | Start with | Check in the game |
| --- | --- | --- |
| Audio and mixing | [Audio capture and playback](../AUDIO.md) and [runtime sound events](../AUDIO_EVENTS.md) | Listen to isolated cues and the full mix. Check repetition, spatial transitions, and the actual playback device for a device issue. |
| Crossfade the ambience across an opening | [Crossfade ambience through a room opening](../AUDIO_EVENTS.md#crossfade-ambience-through-a-room-opening) | Walk in, back out and re-enter with the same two voices. Compare their levels near the face and save in the transition. |
| Audition a dive and return | [Compare a continuous waterline replay](../SHALLOW_WATER.md#compare-a-continuous-waterline-replay) | Start the spatial cues once in air. Carry their phase through the surface, hold at depth, then return to air and compare with a dry replay. |
| Bring in submerged ambience | [Fade in a submerged ambience layer](../AUDIO_EVENTS.md#fade-in-a-submerged-ambience-layer) | Carry a single looping voice below onset, down to full gain, and back to air. Compare the dry lead and tail and check the voice phase after restoring. |
| Blend rain and dry ambience | [Mix continuous ambience with rain](../AUDIO_EVENTS.md#mix-continuous-ambience-with-rain) | Play one voice per layer. Replay dry, light, and heavy rain through one listener route. Check the isolated stems and saved voice phases. |
| Smooth a click when ambience repeats | [Prepare a looping ambience clip](../AUDIO.md#prepare-a-looping-ambience-clip) | Capture several repeats after playing the source once. Check the join, repeat period and cue in the full mix. |
| Compare cue levels across a room transition | [Review stems across a moving listener transition](../AUDIO.md#review-stems-across-a-moving-listener-transition) | Archive the full mix and matching isolated replays. Compare stereo cue levels and the stem-sum residual before, during and after entry. |
| Keep repeated ambience from piling up | [Limit overlapping plays of one emitter](../AUDIO_EVENTS.md#limit-overlapping-plays-of-one-emitter) | Play a held loop, retrigger it at a different level, and verify the rejected logical handle remains observable and silent in the mix. |
| Play footsteps that match the ground | [Planted footsteps](../FOOT_PLANTING.md#play-audio-from-a-plant-acquisition) | Walk from one surface onto another, pause on a moving support, then lift the foot. Match each new voice to the foot, support, and acquisition tick. Listen for a repeated take or a second footfall while the same foot stays planted. |
| Hear a source through a doorway or corridor | [Doorway acoustics](../AUDIO.md#route-sound-through-a-doorway) | Inspect each crossing and compare the stereo return as the same panels close, open and restore from a save. |
| Add a quiet lift-off layer | [Foot release cues](../FOOT_PLANTING.md#add-a-quiet-cue-on-lift-off) | Compare an intentional lift, a step carried by a moving support, and a resumed save. Check which surface selected the cue and when it first reaches the listener. |
| Give an interior its own tail | [Room reverb](../AUDIO.md#give-a-room-a-reverberant-tail) | Inspect the room at each doorway, then compare the return after a short sound with the dry mix. Check the tail across an exit. |
| Blend local room reverb along a walking route | [Listener reverb at an opening](../AUDIO.md#blend-listener-reverb-at-an-opening) | Walk through the fade with a continuous cue. Compare the wet residual to a dry replay and check the saved listener position. |
| Hear a reverberant room from outside | [Room returns through doors](../AUDIO.md#hear-a-room-through-its-doorway) | Play a short impulse before opening the door. Compare the remaining tail with a capture that has the room send disabled. |
| Change a reflection while a sound is playing | [Early reflections](../EARLY_REFLECTIONS.md#playback-and-recovery) | Compare the selected face and recorded stereo on both sides of the handoff. Check that the source still has one voice. |

## Continue an existing project

| Task | Guide and prerequisites | Check the result |
| --- | --- | --- |
| Save after removing played sound emitters | [Emitter lifetime/save task](../AUDIO_EVENTS.md#removing-emitters-and-saving); simulation build, imported mono 48 kHz WAV and hierarchical emitter recipe. Device playback is separate. | Compare surviving voices, sample cursors and allocator after fresh-owner restore; removing every emitter must not recycle handles. The task links an executable relocation/rollback check. |
| Add licensed cues and verify active-sound checkpoint continuity | [Relay Yard audio](../../examples/relay-yard/README.md#optional-licensed-audio); matching Native AOT game, complete component manifest, licensed FBX sources and included sound set. Device checks need Windows Vulkan and an output device; Linux uses `--offline-only`. | Real movement/raycast/Use generates cues; exact fresh restore preserves voice cursor and cadence. Compare continuous device output against a fresh offline replay, then check natural completion without duplicate allocation. Export includes cooked audio and credits; paused stepping does not qualify continuous playback. |
