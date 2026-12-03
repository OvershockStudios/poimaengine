// SPDX-License-Identifier: Apache-2.0
using System.Text.Json;
using Poima.AgentHost;
using SkiaSharp;

namespace Poima.Editor;

internal readonly record struct ReferenceImageRegion(double Left, double Top, double Width, double Height)
{
    public static ReferenceImageRegion? FromDrag(double x, double y, double endX, double endY)
    {
        (x, y, endX, endY) = (Math.Clamp(x, 0, 1), Math.Clamp(y, 0, 1),
            Math.Clamp(endX, 0, 1), Math.Clamp(endY, 0, 1));
        var width = Math.Abs(endX - x);
        var height = Math.Abs(endY - y);
        return width > 0 && height > 0 ? new(Math.Min(x, endX), Math.Min(y, endY), width, height) : null;
    }

    public SKRectI PixelBounds(int width, int height)
    {
        // Roundoff from a saved pixel-aligned region must not add a border pixel on reopen.
        const double epsilon = 1e-9;
        var left = Math.Clamp((int)Math.Floor(Left * width + epsilon), 0, width - 1);
        var top = Math.Clamp((int)Math.Floor(Top * height + epsilon), 0, height - 1);
        var right = Math.Clamp((int)Math.Ceiling((Left + Width) * width - epsilon), left + 1, width);
        var bottom = Math.Clamp((int)Math.Ceiling((Top + Height) * height - epsilon), top + 1, height);
        return new SKRectI(left, top, right, bottom);
    }
}

internal sealed record ReferenceImageSelection(ReferenceImageRegion Region, AgentImage Crop)
{
    public static ReferenceImageSelection Create(AgentImage original, ReferenceImageRegion region)
    {
        using var source = SKBitmap.Decode(original.CopyEncodedBytes());
        if (source is null) throw new InvalidDataException("The attached image could not be decoded.");
        using var subset = new SKBitmap();
        var bounds = region.PixelBounds(source.Width, source.Height);
        if (!source.ExtractSubset(subset, bounds)) throw new InvalidDataException("Select a region inside the attached image.");
        using var encoded = subset.Encode(SKEncodedImageFormat.Png, 100);
        if (encoded is null) throw new InvalidDataException("The image region could not be encoded.");
        var crop = encoded.Size <= AgentImage.MaximumBytes
            ? new AgentImage(encoded.AsSpan())
            : ReferenceImage.Normalize(encoded.AsSpan());
        // Retain the exact fraction of the original attachment covered by the transmitted pixels.
        var snapped = new ReferenceImageRegion((double)bounds.Left / source.Width, (double)bounds.Top / source.Height,
            (double)bounds.Width / source.Width, (double)bounds.Height / source.Height);
        return new ReferenceImageSelection(snapped, crop);
    }
}

internal sealed record ReferenceImageAttachment(string Name, AgentImage Original, ReferenceImageSelection? Selection = null, ReferenceImageMark? Mark = null)
{
    public AgentImage OutgoingImage => Mark?.Image ?? Selection?.Crop ?? Original;

    public string? EditNote(int index)
    {
        if (Mark is { Arrow: var arrow })
            return FormattableString.Invariant(
                $"Image attachment {index + 1} shows the full reference {JsonSerializer.Serialize(Name)} with an arrow pointing to ({arrow.Tip.X:0.######}, {arrow.Tip.Y:0.######}) in normalized coordinates from its top-left. The arrow is the creator’s annotation.");
        if (Selection is not { Region: var region }) return null;
        return FormattableString.Invariant(
            $"Image attachment {index + 1} is a cropped region of {JsonSerializer.Serialize(Name)}. Its normalized bounds from the original image’s top-left (left, top, width, height) are ({region.Left:0.######}, {region.Top:0.######}, {region.Width:0.######}, {region.Height:0.######}).");
    }
}
