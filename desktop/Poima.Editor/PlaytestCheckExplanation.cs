// SPDX-License-Identifier: Apache-2.0
using System.Text.Json;

namespace Poima.Editor;

internal static class PlaytestCheckExplanation
{
    public static string Describe(JsonElement check)
    {
        var observed = Observed(check);
        if (!check.TryGetProperty("expectation", out var expectation))
            return observed;

        var operation = expectation.GetProperty("operator").GetString();
        if (expectation.GetProperty("value_omitted").GetBoolean())
            return $"Expected an exact value. See the check suite for the full value. {observed}";

        var expected = expectation.GetProperty("value");
        return operation switch
        {
            "equals" => $"Expected {Format(expected)}. {observed}",
            "between" => $"Expected a value from {Format(expected[0])} to {Format(expected[1])}, inclusive. {observed}",
            _ => observed
        };
    }

    private static string Observed(JsonElement check)
    {
        if (!check.GetProperty("observed").GetBoolean())
            return "No value was observed at the checked path.";
        if (check.GetProperty("actual_omitted").GetBoolean())
            return "The observed value was too large to show.";
        return $"Observed {Format(check.GetProperty("actual"))}.";
    }

    private static string Format(JsonElement value)
    {
        var text = value.GetRawText();
        if (text.Length <= 256) return text;
        var length = char.IsHighSurrogate(text[255]) ? 255 : 256;
        return text[..length] + "…";
    }
}
