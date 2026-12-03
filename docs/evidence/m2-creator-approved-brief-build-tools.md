# Windows Creator build guidance after brief approval

The automated Windows trial used the preserved 0.0.548 native engine and
desktop bridge with managed Creator built from the 0.0.606 source checkpoint
plus the guidance change. The test host supplied two tool detection results.
One withheld the SDK and Windows build tools. The other supplied the
installed x64 .NET 10 SDK while withholding the C++ toolchain and Windows
SDK. Both projects received the normal precompiled-only standalone profile.

From Creator Home, the trial made a fresh project and approved a brief
requesting a C# lantern interaction. After approval, the workspace showed
that scene editing, play and verification of built-in gameplay were
available. The no-SDK case directed the creator to **Set up gameplay builds**
for C# compilation. The SDK-only case also showed **Build C# and play**
for local preview while directing the creator to setup for standalone C#.

In each case, the trial opened the existing setup window, selected **Done**
and returned to the approved brief and pending build request. The brief file,
project manifest, world and starter C# source retained identical hashes.
Both Creator processes exited normally. The trial exercised setup discovery
and dismissal with controlled tool detection. It used no provider, compiler
setup, or rendered game preview.
