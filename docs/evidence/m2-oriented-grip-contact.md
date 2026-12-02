# Oriented grip contact in native simulation

The Ubuntu Debug headless build of the [oriented attachment guard](../ITEM_ATTACHMENTS.md#require-contact-at-sampled-points)
used an ELF with SHA-256 `2f45272639b70ac94762a54089a0d4a14a94f3f592574a2af01f3856da7b3635`.
It evaluated the skinned mesh and the authored handle surface during a
120-tick hinge curl. The fixture places the sampled pad 34 mm from the
hinge and computes the endpoint angle independently from that lever arm
and a 5 mm signed displacement.

| Authored case | Signed offset | Distance | Normal dot | Outcome |
| --- | ---: | ---: | ---: | --- |
| Behind the intended face | −5.000 mm | 5.000 mm | −0.98913 | Rejected by the −1 mm minimum offset |
| Approach side after curl | +5.000 mm | 5.000 mm | −0.98913 | Accepted and successful retry replayed |
| Outside the edge at the midpoint | 0 mm | 11.000 mm | +1 | Rejected by the 6 mm distance limit |
| Behind the intended face with distance only | −5.000 mm | 5.000 mm | −0.98913 | Accepted by the existing API |

The tests also reject a parallel pad and a collapsed skinned pad when an
alignment limit is set. Two pre/post rejection checkpoint pairs match
exactly. A successful command reuses the ID of the rejected back-side
request and publishes the attachment to the receiving anchor.

- [Sampled attachment](../../tests/item_attachment_surface.py) passed
  74 native calls. Report SHA-256
  `58fc0eb36fefd4528be7bf39807b2739a43ad405acaf554321f664bcc0bd7b26`.
- [Surface observations](../../tests/runtime_surface_measure.py) passed
  38 native calls. Report SHA-256
  `3293640f7d7459fca6e74054c198cc6637f7b5ea825ca9fb0c86b8fa0a8f8b6c`.
- The existing [first-person grip fixture](../../tests/static_hand_grip.py)
  passed 75 calls, including its cold continuation. Report SHA-256
  `ed18ad7aed230738ec920ff966cf66c71c8c4ab48ef9cd7bc115d11fbf5b1572`.
  Its grip playback is a separate compatibility check.
- The contact-shadow and asset-reference schema clients passed their CTests.
  All five fixture processes exited naturally with status 0 and empty
  stderr.

The oriented guards qualify direct JSON attachments on explicitly authored
oriented surfaces. The skinned pad isolates hinge motion and the contact
decision. Anatomical hand fit, rendering, and whole-hand collision remain
outside this check.
