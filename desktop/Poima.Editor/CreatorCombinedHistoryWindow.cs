// SPDX-License-Identifier: Apache-2.0
using Avalonia;
using Avalonia.Automation;
using Avalonia.Controls;
using Avalonia.Layout;
using Avalonia.Media;

namespace Poima.Editor;

internal sealed class CreatorCombinedHistoryWindow : Window
{
    public sealed record Selection(CreatorBuildTeam.HistoricalCombined Entry, bool OpenCopy);

    public CreatorCombinedHistoryWindow(CreatorBuildTeam.HistoricalCombined[] entries)
    {
        Title = "Earlier combined games";
        Width = 600; Height = 400; MinWidth = 465; MinHeight = 335;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        Background = EditorTheme.Brush("#19191C");
        Foreground = EditorTheme.Brush("#F2EDEE");
        FontFamily = new FontFamily("avares://Poima.Editor/Assets#Inter");
        FontSize = 14;
        UseLayoutRounding = true;

        var list = new ListBox { ItemsSource = entries.Select(entry => entry.Label).ToArray() };
        AutomationProperties.SetName(list, "Verified games from earlier rounds");
        list.ContainerPrepared += (_, args) =>
        {
            if (args.Container is ListBoxItem { Content: string label })
                AutomationProperties.SetName(args.Container, label);
        };
        var play = new Button { Content = "Play earlier verified game", IsEnabled = false };
        var copy = new Button { Content = "Open earlier project as copy", IsEnabled = false };
        var done = new Button { Content = "Done", IsCancel = true };
        list.SelectionChanged += (_, _) => play.IsEnabled = copy.IsEnabled = list.SelectedIndex >= 0;
        play.Click += (_, _) => Select(false);
        copy.Click += (_, _) => Select(true);
        done.Click += (_, _) => Close();
        void Select(bool openCopy)
        {
            var index = list.SelectedIndex;
            if (index >= 0) Close(new Selection(entries[index], openCopy));
        }

        var layout = new Grid { RowDefinitions = new RowDefinitions("Auto,*,Auto"), Margin = new Thickness(18), RowSpacing = 12 };
        layout.Children.Add(new TextBlock
        {
            Text = entries.Length == 0 ? "No verified combined games were found in earlier worker rounds."
                : "Choose a verified game from an earlier round. Your current workers and playable build stay selected.",
            TextWrapping = TextWrapping.Wrap
        });
        Grid.SetRow(list, 1);
        layout.Children.Add(list);
        var actions = new WrapPanel { ItemSpacing = 8, LineSpacing = 8, Children = { play, copy, done } };
        Grid.SetRow(actions, 2);
        layout.Children.Add(actions);
        Content = layout;
    }
}
