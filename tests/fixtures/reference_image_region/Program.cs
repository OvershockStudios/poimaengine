// SPDX-License-Identifier: Apache-2.0
using System.Globalization;
using Avalonia;
using Avalonia.Controls;
using Poima.AgentHost;
using Poima.Editor;
using SkiaSharp;

using var raster = new SKBitmap(8, 4);
for (var y = 0; y < raster.Height; ++y)
    for (var x = 0; x < raster.Width; ++x)
        raster.SetPixel(x, y, new SKColor((byte)(x * 30), (byte)(y * 70), 90));
using var encoded = raster.Encode(SKEncodedImageFormat.Png, 100) ?? throw new InvalidOperationException("Fixture encoding failed.");
var original = new AgentImage(encoded.AsSpan());
var defaultAttachment = new ReferenceImageAttachment("reference.png", original);
Require(ReferenceEquals(defaultAttachment.OutgoingImage, original) && defaultAttachment.RegionNote(0) is null, "Unselected attachments unchanged.");

var region = ReferenceImageRegion.FromDrag(.75, 1, .25, .25) ?? throw new InvalidOperationException("Fixture drag failed.");
Require(region == new ReferenceImageRegion(.25, .25, .5, .75), "Reverse drag normalized.");
Require(ReferenceImageRegion.FromDrag(-.5, .5, 1.5, 2) == new ReferenceImageRegion(0, .5, 1, .5), "Drag constrained to raster.");
Require(ReferenceImageRegion.FromDrag(.5, .5, .5, .75) is null, "Zero-width drag leaves no selection.");
var crop = ReferenceImageSelection.Create(original, region);
var edited = defaultAttachment with { Selection = crop };
using var pixels = SKBitmap.Decode(edited.OutgoingImage.CopyEncodedBytes());
Require(pixels.Width == 4 && pixels.Height == 3, "Cropped attachment dimensions.");
for (var y = 0; y < pixels.Height; ++y)
    for (var x = 0; x < pixels.Width; ++x)
        Require(pixels.GetPixel(x, y) == raster.GetPixel(x + 2, y + 1), "Exact pixels preserve origin and axes.");

var bytes = edited.OutgoingImage.CopyEncodedBytes();
var codex = edited.OutgoingImage.CodexInput();
var acp = edited.OutgoingImage.AcpInput();
Require(codex["url"]!.GetValue<string>() == "data:image/png;base64," + Convert.ToBase64String(bytes), "Existing Codex image carries the crop.");
Require(acp["mimeType"]!.GetValue<string>() == "image/png" && acp["data"]!.GetValue<string>() == Convert.ToBase64String(bytes),
    "Existing ACP image carries the crop.");

CultureInfo.CurrentCulture = CultureInfo.GetCultureInfo("fr-FR");
Require(edited.RegionNote(1)!.Contains("Image attachment 2") && edited.RegionNote(1)!.Contains("(0.25, 0.25, 0.5, 0.75)"),
    "Normalized range and attachment order use invariant formatting.");
var cleared = edited with { Selection = null };
Require(ReferenceEquals(cleared.OutgoingImage, original) && original.CopyEncodedBytes().AsSpan().SequenceEqual(encoded.AsSpan()) &&
    cleared.RegionNote(1) is null, "Removing the region restores exact original bytes.");

var edge = ReferenceImageRegion.FromDrag(.3667, .303, .974, .898)!.Value;
var snapped = ReferenceImageSelection.Create(original, edge).Region;
Require(snapped.PixelBounds(8, 4) == edge.PixelBounds(8, 4), "Crop dimensions survive reopening the region editor.");
// Exercise attachment action wrapping with the Creator font and button padding
// in a narrow 240-pixel column at common Windows scale factors.
using var typeface = SKTypeface.FromFile(Path.Combine(AppContext.BaseDirectory, "Inter-Regular.ttf"));
using var font = new SKFont(typeface, 14);
var buttonWidths = new[] { "Select region", "Remove region", "×" }
    .Select(label => (double)Math.Ceiling(font.MeasureText(label) + 26)).ToArray();
foreach (var scale in new[] { 1.25, 1.5 })
{
    var width = 240 / scale;
    var actions = new WrapPanel { ItemSpacing = 6, LineSpacing = 4 };
    foreach (var buttonWidth in buttonWidths) actions.Children.Add(new MeasuredButton(buttonWidth));
    actions.Measure(new Size(width, double.PositiveInfinity));
    actions.Arrange(new Rect(0, 0, width, actions.DesiredSize.Height));
    Require(actions.Children.All(button => button.Bounds.Right <= width) && actions.Children.Any(button => button.Bounds.Y > 0),
        $"Wrapped actions fit a narrow column at {scale:P0} scale.");
    Console.WriteLine(FormattableString.Invariant($"Measured attachment actions fit {width:0} DIP at {scale:P0}."));
}
Console.WriteLine("Image region geometry, PNG pixels, provider payloads, and original restoration passed.");

static void Require(bool condition, string message)
{
    if (!condition) throw new InvalidOperationException(message);
}

sealed class MeasuredButton(double width) : Control
{
    protected override Size MeasureOverride(Size availableSize) => new(width, 34);
}
