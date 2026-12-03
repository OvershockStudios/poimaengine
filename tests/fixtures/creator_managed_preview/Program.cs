// SPDX-License-Identifier: Apache-2.0
using System.Reflection;
using System.Runtime.Loader;
using Avalonia;
using Poima.Editor;

internal static class Program
{
    private const BindingFlags Static = BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;

    [STAThread]
    private static int Main(string[] args)
    {
        if (!OperatingSystem.IsWindows() || args is not [var manifest, var endpoint, var dotnet])
            throw new ArgumentException("Supply the manifest, native endpoint and installed x64 .NET SDK executable.");
        AssemblyLoadContext.Default.Resolving += (context, name) =>
        {
            var path = Path.Combine(AppContext.BaseDirectory, name.Name + ".dll");
            return File.Exists(path) ? context.LoadFromAssemblyPath(path) : null;
        };
        return Run(manifest, endpoint, dotnet);
    }

    private static int Run(string manifest, string endpoint, string dotnet)
    {
        var editor = typeof(App).Assembly;
        Type EditorType(string type) => editor.GetType("Poima.Editor." + type, throwOnError: true)!;
        var program = EditorType("Program");
        var toolchain = EditorType("WindowsBuildToolchain");
        var sdk = toolchain.GetMethod("FindDotnet", Static)!.Invoke(null,
            [new[] { Path.GetDirectoryName(dotnet)! }]) as string;
        if (sdk is null || !string.Equals(sdk, dotnet, StringComparison.OrdinalIgnoreCase))
            throw new ArgumentException("Select a supported installed x64 .NET 10 SDK.", nameof(dotnet));
        var project = AwaitResult(EditorType("ProjectFiles").GetMethod("Open", Static)!.Invoke(null, [manifest, CancellationToken.None]));
        var launch = EditorType("LaunchOptions").GetMethod("Parse", Static)!.Invoke(null,
            [new[] { manifest, "--samples", "1", "--software-ui", "--endpoint", endpoint,
                "--projects", Path.GetDirectoryName(Path.GetDirectoryName(manifest))! }, project, true]);
        // Only prerequisite detection is injected. ConfigureAsync still writes
        // the production precompiled profile and the production App opens it.
        var sdkOnly = Activator.CreateInstance(toolchain, [sdk, null, null]);
        var configured = AwaitResult(EditorType("WindowsGameplayTools").GetMethod("ConfigureAsync", Static)!
            .Invoke(null, [launch, project, sdkOnly]));
        program.GetProperty("CreatorProject", Static)!.SetValue(null, project);
        program.GetProperty("Options", Static)!.SetValue(null, configured);
        return AppBuilder.Configure<App>().UsePlatformDetect()
            .With(new Win32PlatformOptions { RenderingMode = [Win32RenderingMode.Software] })
            .StartWithClassicDesktopLifetime([]);
    }

    private static object AwaitResult(object? value)
    {
        var task = (Task)value!;
        task.GetAwaiter().GetResult();
        return task.GetType().GetProperty("Result")!.GetValue(task)!;
    }
}
