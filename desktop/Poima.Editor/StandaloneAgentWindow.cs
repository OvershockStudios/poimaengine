// SPDX-License-Identifier: Apache-2.0
using System.Text.Json;
using System.Text.Json.Serialization;
using Avalonia;
using Avalonia.Automation;
using Avalonia.Controls;
using Avalonia.Input.Platform;
using Avalonia.Media;

namespace Poima.Editor;

internal sealed class StandaloneAgentWindow : Window
{
    public StandaloneAgentWindow(string executable, string endpoint, string selectedProvider)
    {
        Title = "Connect a standalone agent";
        Width = 630;
        SizeToContent = SizeToContent.Height;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        FontFamily = new FontFamily("avares://Poima.Editor/Assets#Inter");
        FontSize = 14;
        Background = EditorTheme.Brush("#19191C");
        Foreground = EditorTheme.Brush("#F2EDEE");

        var provider = new ComboBox { ItemsSource = new[] { "Codex", "Claude Code", "Antigravity" }, SelectedItem = selectedProvider };
        var instructions = new TextBlock { TextWrapping = TextWrapping.Wrap };
        var configuration = new TextBox { IsReadOnly = true, AcceptsReturn = true, MinHeight = 100, MaxHeight = 230, TextWrapping = TextWrapping.Wrap };
        var status = new TextBlock { TextWrapping = TextWrapping.Wrap };
        var available = Path.IsPathFullyQualified(executable) && File.Exists(executable);
        var copy = new Button { Content = "Copy configuration", IsEnabled = available };
        var close = new Button { Content = "Done" };
        AutomationProperties.SetName(provider, "Standalone agent provider");
        AutomationProperties.SetName(configuration, "Standalone agent configuration");
        AutomationProperties.SetName(status, "Standalone agent copy status");
        AutomationProperties.SetLiveSetting(status, AutomationLiveSetting.Polite);

        void Refresh()
        {
            status.Text = "";
            if (!available)
            {
                instructions.Text = "This Creator installation is missing the Poima command-line executable.";
                return;
            }
            var name = provider.SelectedItem as string;
            instructions.Text = name switch
            {
                "Codex" => "Add this section to Codex’s config.toml. If a poima section exists, update it for this session.",
                "Claude Code" => "Save this as a JSON file and start Claude Code with --mcp-config followed by the file path.",
                _ => "Add the poima server entry to the project’s .agents/mcp_config.json. Keep any existing servers."
            };
            configuration.Text = name == "Codex"
                ? $"[mcp_servers.poima]\ncommand = {TomlString(executable)}\nargs = [\"mcp\", \"--endpoint\", {TomlString(endpoint)}]\n"
                : JsonSerializer.Serialize(new
                {
                    mcpServers = new
                    {
                        poima = new
                        {
                            type = name == "Claude Code" ? "stdio" : null,
                            command = executable,
                            args = new[] { "mcp", "--endpoint", endpoint }
                        }
                    }
                }, new JsonSerializerOptions { WriteIndented = true, DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull });
        }

        provider.SelectionChanged += (_, _) => Refresh();
        copy.Click += async (_, _) =>
        {
            try
            {
                if (Clipboard is not { } clipboard)
                    throw new InvalidOperationException("Clipboard is unavailable.");
                await clipboard.SetTextAsync(configuration.Text ?? "");
                status.Text = "Configuration copied.";
            }
            catch (Exception error) when (error is InvalidOperationException or System.Runtime.InteropServices.ExternalException)
            {
                status.Text = "Clipboard unavailable. Select and copy the text from the configuration box.";
            }
        };
        close.Click += (_, _) => Close();
        Refresh();
        Content = new StackPanel
        {
            Margin = new Thickness(24), Spacing = 12,
            Children =
            {
                new TextBlock
                {
                    Text = "Connect to the open project while this Creator window is running. In the standalone agent, review its own tool approvals. Remove or update this configuration when you finish.",
                    TextWrapping = TextWrapping.Wrap
                },
                provider,
                instructions,
                configuration,
                new WrapPanel { ItemSpacing = 8, LineSpacing = 8, Children = { copy, close } },
                status
            }
        };
    }

    private static string TomlString(string value) =>
        "\"" + value.Replace("\\", "\\\\", StringComparison.Ordinal).Replace("\"", "\\\"", StringComparison.Ordinal) + "\"";
}
