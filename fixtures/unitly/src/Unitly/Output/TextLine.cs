using System.Globalization;

namespace Unitly.Output;

/// <summary>The one line Unitly prints, e.g. "12.5 in = 317.5 mm".</summary>
public static class TextLine
{
    public static string Format(double value, string from, double result, string to) =>
        $"{Number(value)} {from} = {Number(result)} {to}";

    private static string Number(double v) =>
        Math.Round(v, 2).ToString("0.##", CultureInfo.InvariantCulture);
}
