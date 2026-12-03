// SPDX-License-Identifier: Apache-2.0
using System.Net;
using Poima.Launcher;

namespace Poima.Launcher.TestHost;

internal static class Program
{
    [STAThread]
    private static void Main(string[] args)
    {
        if (args is not ["--portable"]) throw new ArgumentException("The test host requires --portable.");
        ApplicationConfiguration.Initialize();
        Application.SetColorMode(SystemColorMode.Dark);
        using var window = new LauncherForm(portable: true, releaseClient: new HttpClient(new TestFeed()));
        Application.Run(window);
    }

    private sealed class TestFeed : HttpMessageHandler
    {
        protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancellationToken)
        {
            const string releases = "https://api.github.com/repos/OvershockStudios/poimaengine/releases?per_page=100&page=1";
            if (request.Method != HttpMethod.Get || request.RequestUri?.AbsoluteUri != releases)
                throw new InvalidOperationException("Unexpected request to the launcher test feed.");
            if (Environment.GetEnvironmentVariable("POIMA_TEST_LAUNCHER_FEED") == "offline")
                throw new HttpRequestException("The launcher test feed is unavailable.");
            return Task.FromResult(new HttpResponseMessage(HttpStatusCode.OK) { Content = new StringContent("[]") });
        }
    }
}
