# Hillside rock contact

A 32 × 32 m hillside, an original faceted rock and two fixed cameras make
an imported-pivot error visible. Terrain rendering and collision use the
same four cooked tiles. The survey rock's authored origin sits at the
terrain height, while its mesh-local bearing points sit above that origin.
The seated reference uses the same mesh with a different authored scale
and placement.

## Reproduce

Set `poima` to the absolute path of a native simulation and Vulkan-enabled
Poima executable and `out` to a new absolute output path. From WSL with
a Windows executable, use an output directory on a Windows drive. Add
`--windows-interop` to every `prepare.py` invocation and replace the
`native_world` assignment below with `native_world=$(wslpath -w "$out/world.json")`.

```sh
sample=examples/terrain-contact-yard/prepare.py
ground=tools/ground_placements.py
native_world="$out/world.json"

python "$sample" prepare "$poima" "$out"
python "$ground" propose "$poima" "$out/contact-plan.json" \
  --world "$native_world" --max-shift-m 0.22 \
  --output "$out/proposal.json" --trace-directory "$out/proposal-wire"
python "$sample" capture "$poima" "$out" --label before
```

Review the signed gaps in `proposal.json`. Each target has seven
explicit bearing points shared with the generated mesh. The proposal
should select one downward shift and leave the seated rock unchanged.
Apply the reviewed edit and reopen the same two cameras.

```sh
python "$ground" apply "$poima" "$out/proposal.json" \
  --world "$native_world" --output "$out/applied.json" --trace-directory "$out/apply-wire"
python "$sample" capture "$poima" "$out" --label after
cmp "$out/before/seated-control.bmp" "$out/after/seated-control.bmp"
```

Each capture directory includes the native frame receipts, image hashes
and wire log. The corrected world remains in `world.json`, and
`before-world.json` preserves the original authored revision. The
terrain recipe, mesh source, ground texture and witness plan are
generated locally with the Python standard library.

## Observed result

On the Windows 0.0.523 AMD Radeon Vulkan run, the target's measured gaps
were 14.0–18.8 cm. The guarded edit lowered it 17.6 cm and moved no other
entity. A fresh native runtime measured all seven points within their
authored tolerances. Both cameras kept identical matrices across revisions.
The control's original 960 × 540 BMPs were byte-identical.

Survey rock before and after, left to right.

![Survey rock before and after](survey-rock.png)

Seated reference before and after, left to right.

![Seated reference before and after](seated-control.png)

These are frozen camera captures and selected collider measurements.
Use the same bearing-point process on other props after identifying
which part of the mesh should meet the terrain.
