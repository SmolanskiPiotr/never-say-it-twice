namespace Unitly.Units;

/// <summary>Every unit Unitly knows. Base units: metre, kilogram, degree Celsius.</summary>
public static class Catalogue
{
    private static readonly Unit[] All =
    {
        Unit.Linear("mm", "length", 0.001),
        Unit.Linear("cm", "length", 0.01),
        Unit.Linear("m", "length", 1),
        Unit.Linear("km", "length", 1000),
        Unit.Linear("in", "length", 0.0254),
        Unit.Linear("ft", "length", 0.3048),
        Unit.Linear("mi", "length", 1609.344),
        Unit.Linear("g", "mass", 0.001),
        Unit.Linear("kg", "mass", 1),
        Unit.Linear("lb", "mass", 0.45359237),
        Unit.Linear("oz", "mass", 0.028349523125),
        new Unit("C", "temperature", v => v, v => v),
        new Unit("F", "temperature", v => (v - 32) * 5 / 9, v => v * 9 / 5 + 32),
        new Unit("K", "temperature", v => v - 273.15, v => v + 273.15),
    };

    public static Unit Find(string symbol) =>
        All.FirstOrDefault(u => u.Symbol == symbol)
        ?? throw new ArgumentException($"unknown unit '{symbol}'");
}
