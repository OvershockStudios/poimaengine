// SPDX-License-Identifier: Apache-2.0
using Avalonia;
using Avalonia.Automation;
using Avalonia.Controls;
using Avalonia.Input;
using Avalonia.Media;
using Avalonia.Media.Imaging;

namespace Poima.Editor;

internal sealed class ReferenceImageRegionWindow : Window
{
    public ReferenceImageRegionWindow(ReferenceImageAttachment attachment)
    {
        Title = "Select image region";
        Width = 780;
        Height = 500;
        MinWidth = 520;
        MinHeight = 340;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        FontFamily = new FontFamily("avares://Poima.Editor/Assets#Inter");
        FontSize = 14;
        Background = EditorTheme.Brush("#211016");
        Foreground = EditorTheme.Brush("#F7E8EB");
        UseLayoutRounding = true;
        using var bytes = new MemoryStream(attachment.Original.CopyEncodedBytes(), writable: false);
        var bitmap = new Bitmap(bytes);
        Closed += (_, _) => bitmap.Dispose();

        var selector = new ImageSurface(bitmap, attachment.Selection?.Region, select: true) { ClipToBounds = true };
        var preview = new ImageSurface(bitmap, selector.Region, select: false);
        AutomationProperties.SetName(selector, "Original image. Drag to select a region.");
        AutomationProperties.SetName(preview, "Cropped region preview");

        var instruction = new TextBlock
        {
            Text = "Drag over the original image. Review the crop before applying it.",
            TextWrapping = TextWrapping.Wrap
        };
        var status = new TextBlock { TextWrapping = TextWrapping.Wrap };
        AutomationProperties.SetLiveSetting(status, AutomationLiveSetting.Polite);
        var useRegion = new Button { Content = "Use region", IsEnabled = selector.Region is not null };
        var cancel = new Button { Content = "Cancel", IsCancel = true };
        selector.SelectionChanged += region =>
        {
            preview.Region = region;
            useRegion.IsEnabled = region is not null && !selector.IsDragging;
            status.Text = region is null ? "Drag to choose a region." : "";
        };
        cancel.Click += (_, _) => Close();
        useRegion.Click += async (_, _) =>
        {
            if (selector.Region is not { } region || !useRegion.IsEnabled) return;
            selector.IsEnabled = useRegion.IsEnabled = false;
            status.Text = "Preparing the crop…";
            try
            {
                var selection = await Task.Run(() => ReferenceImageSelection.Create(attachment.Original, region));
                if (IsVisible) Close(selection);
            }
            catch (InvalidDataException error)
            {
                status.Text = error.Message;
                selector.IsEnabled = useRegion.IsEnabled = true;
            }
        };

        var surfaces = new Grid { ColumnDefinitions = new ColumnDefinitions("3*,2*"), ColumnSpacing = 12 };
        var original = Panel("Original", selector);
        var crop = Panel("Region to send", preview);
        Grid.SetColumn(crop, 1);
        surfaces.Children.Add(original);
        surfaces.Children.Add(crop);
        var buttons = new WrapPanel { ItemSpacing = 8, LineSpacing = 6, Children = { useRegion, cancel } };
        var actions = new StackPanel { Spacing = 4, Children = { status, buttons } };

        var layout = new Grid { Margin = new Thickness(16), RowDefinitions = new RowDefinitions("Auto,*,Auto"), RowSpacing = 8 };
        Grid.SetRow(surfaces, 1);
        Grid.SetRow(actions, 2);
        layout.Children.Add(instruction);
        layout.Children.Add(surfaces);
        layout.Children.Add(actions);
        Content = layout;
    }

    private static DockPanel Panel(string title, Control surface)
    {
        var heading = new TextBlock { Text = title, Margin = new Thickness(0, 0, 0, 4) };
        DockPanel.SetDock(heading, Avalonia.Controls.Dock.Top);
        return new DockPanel { LastChildFill = true, Children = { heading, surface } };
    }

    private sealed class ImageSurface(Bitmap image, ReferenceImageRegion? region, bool select) : Control
    {
        private static readonly Pen SelectionBorder = new(Brushes.White, 2);
        private static readonly Pen SelectionShadow = new(Brushes.Black, 4);
        private ReferenceImageRegion? region = region;
        private IPointer? pointer;
        private Point start;
        private ReferenceImageRegion? drag;

        public event Action<ReferenceImageRegion?>? SelectionChanged;
        public bool IsDragging => pointer is not null;
        public ReferenceImageRegion? Region
        {
            get => region;
            set { region = value; InvalidateVisual(); }
        }

        private Rect FullSource => new(0, 0, image.PixelSize.Width, image.PixelSize.Height);
        private Rect Fit(Rect source)
        {
            var scale = Math.Min(Bounds.Width / source.Width, Bounds.Height / source.Height);
            var width = source.Width * scale;
            var height = source.Height * scale;
            return new Rect((Bounds.Width - width) / 2, (Bounds.Height - height) / 2, width, height);
        }

        private Rect Pixels(ReferenceImageRegion selection)
        {
            var bounds = selection.PixelBounds(image.PixelSize.Width, image.PixelSize.Height);
            return new Rect(bounds.Left, bounds.Top, bounds.Width, bounds.Height);
        }

        public override void Render(DrawingContext context)
        {
            var bounds = new Rect(Bounds.Size);
            if (bounds.Width <= 0 || bounds.Height <= 0) return;
            context.FillRectangle(Brushes.DimGray, bounds);
            var selected = pointer is null ? Region : drag;
            if (!select && selected is null) return;
            var source = !select && selected is { } crop ? Pixels(crop) : FullSource;
            var destination = Fit(source);
            var scaleX = image.Size.Width / image.PixelSize.Width;
            var scaleY = image.Size.Height / image.PixelSize.Height;
            context.DrawImage(image, new Rect(source.X * scaleX, source.Y * scaleY,
                source.Width * scaleX, source.Height * scaleY), destination);

            if (!select || selected is not { } selection) return;
            var selectedPixels = Pixels(selection);
            var scale = destination.Width / FullSource.Width;
            var box = new Rect(destination.X + selectedPixels.X * scale, destination.Y + selectedPixels.Y * scale,
                selectedPixels.Width * scale, selectedPixels.Height * scale);
            context.DrawRectangle(null, SelectionShadow, box);
            context.DrawRectangle(null, SelectionBorder, box);
        }

        protected override void OnPointerPressed(PointerPressedEventArgs e)
        {
            base.OnPointerPressed(e);
            if (!select || pointer is not null || !e.GetCurrentPoint(this).Properties.IsLeftButtonPressed ||
                !Fit(FullSource).Contains(e.GetPosition(this))) return;
            pointer = e.Pointer;
            start = Relative(e.GetPosition(this));
            pointer.Capture(this);
            UpdateDrag(e.GetPosition(this));
            e.Handled = true;
        }

        protected override void OnPointerMoved(PointerEventArgs e)
        {
            base.OnPointerMoved(e);
            if (pointer != e.Pointer) return;
            UpdateDrag(e.GetPosition(this));
            e.Handled = true;
        }

        protected override void OnPointerReleased(PointerReleasedEventArgs e)
        {
            base.OnPointerReleased(e);
            if (pointer != e.Pointer || e.InitialPressMouseButton != MouseButton.Left) return;
            UpdateDrag(e.GetPosition(this));
            Region = drag ?? Region;
            pointer = null;
            e.Pointer.Capture(null);
            SelectionChanged?.Invoke(Region);
            e.Handled = true;
        }

        protected override void OnPointerCaptureLost(PointerCaptureLostEventArgs e)
        {
            base.OnPointerCaptureLost(e);
            if (pointer != e.Pointer) return;
            pointer = null;
            drag = null;
            InvalidateVisual();
            SelectionChanged?.Invoke(Region);
        }

        private Point Relative(Point p)
        {
            var imageBounds = Fit(FullSource);
            return new Point((p.X - imageBounds.X) / imageBounds.Width, (p.Y - imageBounds.Y) / imageBounds.Height);
        }

        private void UpdateDrag(Point p)
        {
            var end = Relative(p);
            drag = ReferenceImageRegion.FromDrag(start.X, start.Y, end.X, end.Y);
            InvalidateVisual();
            SelectionChanged?.Invoke(drag);
        }
    }
}
