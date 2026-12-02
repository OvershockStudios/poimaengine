# Creator Home after a direct project launch

A Windows test used a private 0.0.505 native package with a replacement
Creator assembly. The fixture created two real projects using the native
CLI. One lived inside its isolated Home folder and one outside it.

The scoped recent-project preference file was absent at the start.
`Poima.Editor.exe --creator <external-project> --projects <home-folder> --software-ui`
opened the external workspace. After it closed, the production preference
file contained exactly one entry with the native project ID and manifest
path. A fresh Home process with the same `--projects` folder selected that
project by default and exposed the exact manifest path. Both editor
processes closed normally. The check used no file picker or Vulkan
rendering.

Reproduce with
`tests/creator_recent_projects.ps1 -Editor <Poima.Editor.exe> -Output <unused-folder> -DirectStartup`.
The test uses the normal user-local store with a unique Home folder key.
The separate seeded fixture checks selecting an external project from
Home, skipping a missing entry, and updating recency.

| Direct-start artifact | SHA-256 |
| --- | --- |
| Windows native CLI | `2619ff3cf63e31aa6bc965eeba464dfd272a5ced34bbc6da265b509cb394ce23` |
| Candidate Creator assembly | `e664b89be6dae9294960c861dd73fdc531d863d59841b4a1737e3ae21f0588db` |
| Test report | `1a988907bd00755848e108fbd89e3398272069d262018c487a7603659aae7a17` |
