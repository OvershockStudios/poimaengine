# SHA-256 export benchmark

<!-- SPDX-License-Identifier: Apache-2.0 -->

The hash compressor in `7d5d83375d766fc0268436ba0bd714c7a5e7a5b0` uses
x86 SHA instructions when the CPU advertises the instructions required by the
Clang or GCC implementation. All other builds and processors use the portable
compressor. Both paths share FIPS 180-4 padding and produce the same lowercase
digest. Export retains its original validation and file re-reads.

## Reproduce the checks

Build the existing native hash test from a configured Poima build with tests
enabled. It exercises the active processor path. Fixed expected digests cover
the empty and standard vectors, both padding cases across successive blocks,
and unaligned multi-block input. The patterned byte sequence uses Python
`hashlib.sha256(bytes((37 * i + 11) % 256 for i in range(length)))` as its
independent oracle. Test execution uses no external crypto library.

```sh
cmake --build "$build" --target poima-hash-test
ctest --test-dir "$build" -R '^asset_hash$' --output-on-failure
```

For export timing, create one project with `poima project create`. Run
`poima project build <manifest> --runtime <installed-runtime> --output <fresh-directory>`
with each host binary. Use the same project and a renderer-enabled distribution
matching the host version. Warm the filesystem cache, pin the process to one
CPU, and measure wall time through natural exit. Verify the SHA-256 and size of
every `game.json` inventory entry with an independent implementation, then
compare the complete output trees including their manifests. Recheck the
source project and distribution inventory. The measured check also changed a
staged file and verified that `poima game inspect` rejected it.

## Measured scope

The benchmark ran on Ubuntu on one logical CPU of an Intel Core Ultra 7 270K
Plus with Clang 21.1.8. The host was the 0.0.498 debug CLI, relinked in a separate
directory to vary the hash implementation and its optimization level. The
`-O3` column optimizes only the hash object. It does not represent a complete
Release build. All four runs exported the same 105,206,271-byte Windows game
payload and the same manifest. No renderer or desktop activity was timed.

| Hash implementation | Debug hash `-O0` | Optimized hash `-O3` |
| --- | ---: | ---: |
| Original project build | 47.785 s | 2.596 s |
| Candidate project build | 1.934 s | 0.660 s |
| Original standalone hash pass | 8.902 s | 0.409 s |
| Candidate standalone hash pass | 0.280 s | 0.044 s |
| Portable standalone hash pass | 2.792 s | 0.350 s |

The standalone pass used 117,365,497 bytes from an installed Linux distribution.
An initial export correctly refused that distribution because it was
headless. The measured export used the unmodified Windows runtime descriptor
and complete Windows payload. Standalone Ubuntu checks matched 254 `hashlib`
vectors at each optimization level using hardware dispatch and a separately
compiled portable path. Native Windows Clang matched all 254 through default
dispatch. The integrated implementation also passed native WSL GCC
AddressSanitizer and UndefinedBehaviorSanitizer checks on those vectors.

| Input or result | SHA-256 |
| --- | --- |
| Original `src/hash.cpp` | `72a251370332fc6d842169ff19e8eace728d2ee73d5f5a1706f1dba2501e21d5` |
| Integrated `src/hash.cpp` | `7d45820b76906b25231192c2df53c151016dfd7ba10f023072c5ab5e10b6d409` |
| Original Linux 0.0.498 host executable | `989e2684dd27f4c24a55dfca35b3cf08fd2d1c4d274ca3491cff1896d91f1ebd` |
| Installed Windows 0.0.498 runtime descriptor | `b5f0debfca05339c18bb2de1c01794e9229a6337bf803fd131d7e3d02db6e876` |
| Installed Windows 0.0.498 executable | `c17f5947fc2bc8b5aa654b8420f254a91a5f62e8b3fa228628156250661e6905` |
| Matching output `game.json` | `cbceac09da6f78fb9f91ac3283b9c89bf3acc2cafce69e6f4a9f880559304596` |
