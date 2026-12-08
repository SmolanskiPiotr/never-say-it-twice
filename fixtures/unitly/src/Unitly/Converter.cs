using Unitly.Units;

namespace Unitly;

public static class Converter
{
    public static double Convert(double value, string from, string to)
    {
        var a = Catalogue.Find(from);
        var b = Catalogue.Find(to);
        if (a.Dimension != b.Dimension)
            throw new ArgumentException($"can't convert {a.Dimension} ({from}) to {b.Dimension} ({to})");
        return b.FromBase(a.ToBase(value));
    }
}
