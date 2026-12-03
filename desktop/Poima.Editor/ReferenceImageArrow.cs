// SPDX-License-Identifier: Apache-2.0
using Avalonia;
using Poima.AgentHost;
using SkiaSharp;

namespace Poima.Editor;

internal static class ReferenceImageLayout
{
    internal static Rect Fit(Size area, Size raster)
    {
        var scale = Math.Min(area.Width / raster.Width, area.Height / raster.Height);
        var width = raster.Width * scale;
        var height = raster.Height * scale;
        return new Rect((area.Width - width) / 2, (area.Height - height) / 2, width, height);
    }

    internal static Point Relative(Rect image, Point p) =>
        new((p.X - image.X) / image.Width, (p.Y - image.Y) / image.Height);
}

internal readonly record struct ReferenceImageArrow(Point Start, Point Tip)
{
    internal static ReferenceImageArrow? FromDrag(Point start, Point tip, Size raster)
    {
        static Point Clamp(Point p) => new(Math.Clamp(p.X, 0, 1), Math.Clamp(p.Y, 0, 1));
        var arrow = new ReferenceImageArrow(Clamp(start), Clamp(tip));
        var line = Difference(PixelPoint(arrow.Tip, raster), PixelPoint(arrow.Start, raster));
        return line.Length >= Math.Max(2, Math.Min(raster.Width, raster.Height) * .02) ? arrow : null;
    }

    private static Vector Difference(Point a, Point b) => new(a.X - b.X, a.Y - b.Y);

    private static Point PixelPoint(Point p, Size size) => new(p.X * size.Width, p.Y * size.Height);

    internal (Point Tail, Point Tip, Point Left, Point Right, double Width) Geometry(Size size)
    {
        var tail = PixelPoint(Start, size);
        var tip = PixelPoint(Tip, size);
        var line = Difference(tip, tail);
        var unit = line / line.Length;
        var cross = new Vector(-unit.Y, unit.X);
        var edge = Math.Min(size.Width, size.Height);
        var head = Math.Min(line.Length * .48, Math.Max(5, edge * .065));
        var basePoint = tip - unit * head;
        return (tail, tip, basePoint + cross * (head * .56), basePoint - cross * (head * .56),
            Math.Max(1.5, edge * .012));
    }
}

internal sealed record ReferenceImageMark(ReferenceImageArrow Arrow, AgentImage Image)
{
    internal const uint Highlight = 0xffffda57;

    internal static ReferenceImageMark Create(AgentImage original, ReferenceImageArrow arrow)
    {
        using var source = SKBitmap.Decode(original.CopyEncodedBytes());
        if (source is null) throw new InvalidDataException("The attached image could not be decoded.");
        var (tail, tip, left, right, width) = arrow.Geometry(new Size(source.Width, source.Height));
        using var canvas = new SKCanvas(source);
        using var stroke = new SKPaint { IsAntialias = true, StrokeCap = SKStrokeCap.Round };
        void Draw(Point from, Point to) => canvas.DrawLine(
            (float)from.X, (float)from.Y, (float)to.X, (float)to.Y, stroke);
        foreach (var isOutline in new[] { true, false })
        {
            stroke.Color = isOutline ? SKColors.Black : new SKColor(Highlight);
            stroke.StrokeWidth = (float)(isOutline ? width * 2 : width);
            Draw(tail, tip);
            Draw(left, tip);
            Draw(right, tip);
        }
        canvas.Flush();
        using var encoded = source.Encode(SKEncodedImageFormat.Png, 100);
        if (encoded is null) throw new InvalidDataException("The marked image could not be encoded.");
        return new(arrow, encoded.Size <= AgentImage.MaximumBytes
            ? new AgentImage(encoded.AsSpan())
            : ReferenceImage.Normalize(encoded.AsSpan()));
    }
}
