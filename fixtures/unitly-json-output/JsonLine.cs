using System.Globalization;

namespace Unitly.Output;

/// <summary>A JSON form of the printed line, for the label printer's new firmware (WIP).</summary>
public static class JsonLine
{
    public static string Format(double value, string from, double result, string to) =>
        string.Create(CultureInfo.InvariantCulture,
            $"{{\"value\":{value},\"from\":\"{from}\",\"result\":{Math.Round(result, 4)},\"to\":\"{to}\"}}");
}
