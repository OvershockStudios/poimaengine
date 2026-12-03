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
Require(ReferenceEquals(defaultAttachment.OutgoingImage, original) && defaultAttachment.EditNote(0) is null, "Unselected attachments unchanged.");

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
Require(edited.EditNote(1)!.Contains("Image attachment 2") && edited.EditNote(1)!.Contains("(0.25, 0.25, 0.5, 0.75)"),
    "Normalized range and attachment order use invariant formatting.");
var cleared = edited with { Selection = null };
Require(ReferenceEquals(cleared.OutgoingImage, original) && original.CopyEncodedBytes().AsSpan().SequenceEqual(encoded.AsSpan()) &&
    cleared.EditNote(1) is null, "Removing the region restores exact original bytes.");

var edge = ReferenceImageRegion.FromDrag(.3667, .303, .974, .898)!.Value;
var snapped = ReferenceImageSelection.Create(original, edge).Region;
Require(snapped.PixelBounds(8, 4) == edge.PixelBounds(8, 4), "Crop dimensions survive reopening the region editor.");
// Exercise attachment action wrapping with the Creator font and button padding
// in a narrow 240-pixel column at common Windows scale factors.
using var typeface = SKTypeface.FromFile(Path.Combine(AppContext.BaseDirectory, "Inter-Regular.ttf"));
using var font = new SKFont(typeface, 14);
var buttonWidths = new[] { "Select region", "Point with arrow", "Remove arrow", "×" }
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
var sourceSize = new Size(480, 320);
var sourceTail = new Point(.25, .25);
var sourceTip = new Point(.75, .75);
var arrow = ReferenceImageArrow.FromDrag(sourceTail, sourceTip, sourceSize)!.Value;
foreach (var dpi in new[] { 1.0, 1.25, 1.5, 2.0 })
{
    // Portrait and landscape windows exercise both letterbox axes.
    foreach (var viewport in new[] { new Size(760, 420), new Size(540, 630) })
    {
        var image = ReferenceImageLayout.Fit(new Size(viewport.Width / dpi, viewport.Height / dpi), sourceSize);
        Point Project(Point p) => new(image.X + image.Width * p.X, image.Y + image.Height * p.Y);
        var projected = ReferenceImageArrow.FromDrag(ReferenceImageLayout.Relative(image, Project(sourceTail)),
            ReferenceImageLayout.Relative(image, Project(sourceTip)), sourceSize)!.Value;
        Require(Near(projected.Start, arrow.Start) && Near(projected.Tip, arrow.Tip),
            $"Arrow pointing at the same original detail survives a {dpi:P0} device scale and letterbox.");
    }
}
Require(ReferenceImageArrow.FromDrag(sourceTail, sourceTail, sourceSize) is null, "Click without a drag leaves the draft intact.");
Require(ReferenceImageArrow.FromDrag(sourceTail, new Point(1.2, 1.3), sourceSize)!.Value.Tip == new Point(1, 1),
    "Captured pointer can leave the viewport without placing the tip outside the original.");
using var full = new SKBitmap((int)sourceSize.Width, (int)sourceSize.Height);
var background = new SKColor(20, 90, 160);
full.Erase(background);
using var fullPng = full.Encode(SKEncodedImageFormat.Png, 100);
var fullOriginal = new AgentImage(fullPng.AsSpan());
var mark = ReferenceImageMark.Create(fullOriginal, arrow);
var marked = new ReferenceImageAttachment("full.png", fullOriginal, Mark: mark);
using var wirePng = SKBitmap.Decode(marked.OutgoingImage.CopyEncodedBytes());
Require(wirePng.Width == full.Width && wirePng.Height == full.Height, "Mark keeps the full image.");
var (tail, tip, left, right, _) = arrow.Geometry(sourceSize);
var highlight = new SKColor(ReferenceImageMark.Highlight);
foreach (var p in new[] { tip, (tail + (tip - tail) * .5), (left + (tip - left) * .5), (right + (tip - right) * .5) })
    Require(wirePng.GetPixel((int)p.X, (int)p.Y) == highlight, "PNG contains the shaft, both arrowhead strokes and exact tip.");
Require(wirePng.GetPixel(8, 8) == background && fullOriginal.CopyEncodedBytes().AsSpan().SequenceEqual(fullPng.AsSpan()),
    "PNG preserves distant pixels and leaves the original image bytes unchanged.");
var savedBytes = marked.OutgoingImage.CopyEncodedBytes();
for (var retry = 0; retry < 2; retry++)
{
    Require(marked.OutgoingImage.CodexInput()["url"]!.GetValue<string>() == "data:image/png;base64," + Convert.ToBase64String(savedBytes),
        "Codex initial send and retry use exact PNG.");
    Require(marked.OutgoingImage.AcpInput()["data"]!.GetValue<string>() == Convert.ToBase64String(savedBytes),
        "ACP initial send and retry use exact PNG.");
}
Require(marked.EditNote(2)!.Contains("Image attachment 3") && marked.EditNote(2)!.Contains("(0.75, 0.75)"),
    "Annotation note identifies the ordered attachment and invariant normalized tip.");
var unmarked = marked with { Mark = null };
Require(ReferenceEquals(unmarked.OutgoingImage, fullOriginal) && unmarked.EditNote(2) is null,
    "Undo restores identity and drops the outgoing annotation.");
using var noise = new SKBitmap(1536, 1024);
var random = new Random(42);
for (var y = 0; y < noise.Height; ++y)
    for (var x = 0; x < noise.Width; ++x)
        noise.SetPixel(x, y, new SKColor((uint)random.Next(1 << 24) | 0xff000000));
using var originalJpeg = noise.Encode(SKEncodedImageFormat.Jpeg, 85);
using var unboundedPng = noise.Encode(SKEncodedImageFormat.Png, 100);
Require(originalJpeg.Size < AgentImage.MaximumBytes && unboundedPng.Size > AgentImage.MaximumBytes,
    "The noisy JPEG fixture forces the marked PNG to use the attachment size limit.");
var largeMark = ReferenceImageMark.Create(new AgentImage(originalJpeg.AsSpan()), arrow);
var largeBytes = largeMark.Image.CopyEncodedBytes();
using var bounded = SKBitmap.Decode(largeBytes);
Require(largeBytes.Length <= AgentImage.MaximumBytes && bounded.Width < noise.Width &&
    Math.Abs((double)bounded.Width / bounded.Height - (double)noise.Width / noise.Height) < .01,
    "Large marked references stay bounded and keep the full image aspect ratio.");
Console.WriteLine("Full-image arrow geometry, PNG and both retry payloads passed.");
Console.WriteLine("Image region geometry, PNG pixels, provider payloads, and original restoration passed.");

static bool Near(Point first, Point second) => Math.Abs(first.X - second.X) < 1e-9 && Math.Abs(first.Y - second.Y) < 1e-9;

static void Require(bool condition, string message)
{
    if (!condition) throw new InvalidOperationException(message);
}

sealed class MeasuredButton(double width) : Control
{
    protected override Size MeasureOverride(Size availableSize) => new(width, 34);
}
