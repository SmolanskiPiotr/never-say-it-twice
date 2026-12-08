namespace Unitly.Units;

/// <summary>A unit: its symbol, its dimension, and how to get to and from the base unit.</summary>
public sealed record Unit(string Symbol, string Dimension, Func<double, double> ToBase, Func<double, double> FromBase)
{
    public static Unit Linear(string symbol, string dimension, double factor) =>
        new(symbol, dimension, v => v * factor, v => v / factor);
}
