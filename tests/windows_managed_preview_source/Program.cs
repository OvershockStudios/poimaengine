// SPDX-License-Identifier: Apache-2.0
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Text.Json;
using System.Text.Json.Nodes;
using Poima.AgentHost;
using Poima.Editor;

if (!OperatingSystem.IsWindows() || args.Length is not (1 or 2 or 5))
    throw new ArgumentException("Run on Windows with a new test directory.");

if (args is [var interruptedRoot, "interrupt"])
{
    var path = Path.Combine(interruptedRoot, ManagedPreviewSource.RelativePath);
    var before = ManagedPreviewSource.Read(interruptedRoot);
    var pendingRecovery = Path.Combine(Path.GetDirectoryName(path)!, $"preview-source-{Guid.NewGuid():N}.recovery");
    File.WriteAllText(Path.ChangeExtension(pendingRecovery, ".receipt"), before.Sha256);
    File.Move(path, pendingRecovery);
    return 0;
}

if (args is [var project, var digest, var id, var ready, var go])
{
    File.WriteAllText(ready, id);
    if (!SpinWait.SpinUntil(() => File.Exists(go), TimeSpan.FromSeconds(15))) return 2;
    try
    {
        ManagedPreviewSource.Replace(project, digest, id);
        return 0;
    }
    catch (Exception error) when (error is IOException or InvalidOperationException)
    {
        Console.WriteLine(error.Message);
        return 1;
    }
}

var root = Directory.CreateDirectory(args[0]).FullName;
Require(!Directory.EnumerateFileSystemEntries(root).Any(), "Use an empty test directory.");
var playtestHash = new string('c', 64);
var playtest = new JsonObject
{
    ["action"] = "playtest", ["expected_assembly_sha256"] = playtestHash,
    ["steps"] = JsonNode.Parse("""[{"ticks":1,"move":[0.5,-1],"use":true},{"ticks":119}]""")
};
var request = ManagedPreviewTool.Read(playtest);
Require(request.ExpectedAssemblySha256 == playtestHash && request.Steps is { Count: 2 } &&
    request.Steps[0] == new ManagedPreviewStep(1, 0.5, -1, true) &&
    request.Steps[1] == new ManagedPreviewStep(119, 0, 0, false), "Bounded semantic steps and defaults");
playtest["steps"]!.AsArray()[1]!["ticks"] = 120;
Reject<ArgumentException>(() => ManagedPreviewTool.Read(playtest));
playtest["steps"] = JsonNode.Parse("""[{"ticks":1,"move":[0,1.1]}]""");
Reject<ArgumentException>(() => ManagedPreviewTool.Read(playtest));
playtest["steps"] = JsonNode.Parse("""[{"ticks":1,"entity":"other"}]""");
Reject<ArgumentException>(() => ManagedPreviewTool.Read(playtest));

var source = Path.Combine(root, ManagedPreviewSource.RelativePath);
Directory.CreateDirectory(Path.GetDirectoryName(source)!);
File.WriteAllText(source, "original");
var original = ManagedPreviewSource.Read(root);
using (var incumbent = new FileStream(source, FileMode.Open, FileAccess.Write, FileShare.None))
{
    Reject<IOException>(() => ManagedPreviewSource.Replace(root, original.Sha256, "losing write"));
    incumbent.Position = 0;
    incumbent.SetLength(0);
    incumbent.Write("incumbent wins"u8);
}
Require(File.ReadAllText(source) == "incumbent wins", "An overlapping incumbent's bytes must survive.");
Reject<InvalidOperationException>(() => ManagedPreviewSource.Replace(root, original.Sha256, "stale write"));

var alias = Path.Combine(root, "outside-source-alias.txt");
Require(CreateHardLinkW(alias, source, IntPtr.Zero), "Could not create the NTFS hardlink fixture.");
Reject<InvalidOperationException>(() => ManagedPreviewSource.Read(root));
Reject<InvalidOperationException>(() => ManagedPreviewSource.Replace(root, original.Sha256, "alias write"));
Require(File.ReadAllText(alias) == "incumbent wins", "An aliased file must not change.");
File.Delete(alias);

var initial = ManagedPreviewSource.Read(root);
var goFile = Path.Combine(root, "go");
using var first = Writer("first");
using var second = Writer("second");
try
{
    Require(SpinWait.SpinUntil(() => File.Exists(Path.Combine(root, "first-ready")) &&
        File.Exists(Path.Combine(root, "second-ready")), TimeSpan.FromSeconds(15)), "Both writer processes must reach the barrier.");
    File.WriteAllText(goFile, "go");
    await Task.WhenAll(first.WaitForExitAsync(), second.WaitForExitAsync()).WaitAsync(TimeSpan.FromSeconds(15));
    Require(new[] { first.ExitCode, second.ExitCode }.Order().SequenceEqual(new[] { 0, 1 }),
        "Exactly one of two live write owners must win.");
    Require(File.ReadAllText(source) == (first.ExitCode == 0 ? "first" : "second"), "The winning writer's bytes must survive.");
}
finally
{
    foreach (var writer in new[] { first, second })
        if (!writer.HasExited)
        {
            writer.Kill();
            await writer.WaitForExitAsync();
        }
}

var expected = ManagedPreviewSource.Read(root);
var recovery = Path.Combine(Path.GetDirectoryName(source)!, $"preview-source-{Guid.NewGuid():N}.recovery");
var receipt = Path.ChangeExtension(recovery, ".receipt");
using (var interruptedProcess = Launch(root, "interrupt"))
{
    await interruptedProcess.WaitForExitAsync().WaitAsync(TimeSpan.FromSeconds(15));
    Require(interruptedProcess.ExitCode == 0 && !File.Exists(source), "The interrupted layout must survive process exit.");
}
ManagedPreviewSource.Recover(root);
Require(ManagedPreviewSource.Read(root) == expected && Directory.EnumerateFiles(Path.GetDirectoryName(source)!).Count() == 1,
    "The missing-source interruption must restore the recorded original.");
File.WriteAllText(receipt, expected.Sha256);
File.Move(source, recovery);
File.WriteAllText(source, "independent replacement");
Reject<InvalidOperationException>(() => ManagedPreviewSource.Read(root));
Require(File.ReadAllText(source) == "independent replacement" && File.ReadAllText(recovery) == expected.Text,
    "Reconciliation preserves both files.");
File.Delete(source);
File.WriteAllText(recovery, "unexpected recovery contents");
Reject<InvalidOperationException>(() => ManagedPreviewSource.Read(root));
Require(!File.Exists(source) && File.ReadAllText(recovery) == "unexpected recovery contents",
    "Bytes that differ from the receipt cannot become current.");
Console.WriteLine(JsonSerializer.Serialize(new
{
    passed = true, blocked_overlapping_owner = true, independent_writers = new { first.ExitCode, second = second.ExitCode },
    hardlink_rejected = true, interrupted_restore = true, competing_replacement_preserved = true, modified_recovery_rejected = true
}));
return 0;

Process Writer(string id) => Launch(root, initial.Sha256, id, Path.Combine(root, $"{id}-ready"), goFile);
static Process Launch(params string[] arguments)
{
    var start = new ProcessStartInfo(Environment.ProcessPath!) { UseShellExecute = false };
    if (Path.GetFileNameWithoutExtension(start.FileName).Equals("dotnet", StringComparison.OrdinalIgnoreCase))
        start.ArgumentList.Add(typeof(Program).Assembly.Location);
    foreach (var argument in arguments)
        start.ArgumentList.Add(argument);
    return Process.Start(start) ?? throw new InvalidOperationException("Could not start writer.");
}
static void Require(bool value, string message)
{
    if (!value) throw new InvalidOperationException(message);
}
static void Reject<T>(Action action) where T : Exception
{
    try { action(); }
    catch (T) { return; }
    throw new InvalidOperationException($"Expected {typeof(T).Name}.");
}
[DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
[return: MarshalAs(UnmanagedType.Bool)]
static extern bool CreateHardLinkW(string newPath, string existingPath, IntPtr security);
