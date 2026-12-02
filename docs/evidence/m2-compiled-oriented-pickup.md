# Compiled oriented pickup in native simulation

The [compiled pickup fixture](../../tests/fixtures/item_pickup_orientation_gameplay/README.md)
used the Ubuntu Debug headless runtime with ELF SHA-256
`9a1cd2125768420e011996e399d5f847045c35c3f6cf541115b9db2369c79bf8`.
The gameplay module receives the same semantic drop, curl and pickup
actions in CoreCLR and Native AOT. It tests a skinned pad, authored handle
face and dynamic release body.

On the first pickup, the measured distance was **5.007 mm** inside the
**7 mm** distance cap. The measured signed offset was **−5.007 mm**,
below the **−1 mm** bound. Both builds reported a typed minimum-offset
miss and kept the release body. After the 120-tick curl, the committed
pose measured **+4.993 mm** offset, **4.993 mm** distance and **−0.98913**
normal alignment. The same guarded pickup then attached the object to
the receiving hand and retired the release body.

- CoreCLR passed 67 RPCs. A compatible assembly reload changed the
  callback's revision witness while preserving typed state and the
  pending native miss. The restored miss and later continuation each
  matched their warm archive byte-for-byte. Report SHA-256
  `5b93b9221c07bc87ab1f74076ce54b4d84f9919de9d53cd9b626b137132b3115`.
- A published Linux Native AOT module passed 68 RPCs and the same two
  complete archive comparisons. The module and descriptor were loaded
  from a relocated directory while the original artifact and fixture
  project were withdrawn. The loaded module reported no dynamic code
  support and had only system ELF dependencies. Library SHA-256
  `3dc7afb54409e2d3c911cc24b048053a75d91c7747f7580b7e0b9ecab1c79f53`.
  Report SHA-256
  `b16f509af2a26809efff8213a4591375d99b2cc6f6884a705646332e741c4e96`.
- A retained host lacking the named feature rejected the new artifact
  at load. A distance-only Native AOT pickup built using the previous SDK
  passed 148 RPCs against the new host, including its cold saves.
  Report SHA-256
  `beb306afa6b03994875055cc3049194d41ba21576f1fc6a184bcdbf614f90403`.
- The native compatibility policy and two adjacent schema clients
  passed, plus 81 file-only runtime descriptor checks. All eleven
  successful fixture owners closed naturally with code 0 and empty stderr.

This qualification covers the published gameplay module and headless action
sequence. A renderer bundle, physical inputs and presented motion are
separate evidence scopes.
