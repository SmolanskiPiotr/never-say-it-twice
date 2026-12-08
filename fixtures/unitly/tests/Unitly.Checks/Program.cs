using Unitly;
using Unitly.Output;

var failures = 0;

void Check(string name, bool ok)
{
    Console.WriteLine($"{(ok ? "PASS" : "FAIL")}  {name}");
    if (!ok) failures++;
}

static bool Near(double a, double b) => Math.Abs(a - b) < 1e-9;

Check("inches to millimetres", Near(Converter.Convert(12.5, "in", "mm"), 317.5));
Check("miles to kilometres", Near(Converter.Convert(1, "mi", "km"), 1.609344));
Check("pounds to kilograms", Near(Converter.Convert(1, "lb", "kg"), 0.45359237));
Check("Fahrenheit to Celsius", Near(Converter.Convert(212, "F", "C"), 100));
Check("Kelvin to Fahrenheit", Near(Converter.Convert(0, "K", "F"), -459.67));
Check("length to mass is refused", Throws(() => Converter.Convert(1, "m", "kg")));
Check("an unknown unit is refused", Throws(() => Converter.Convert(1, "m", "furlong")));
Check("the line rounds to two places", TextLine.Format(70, "F", 21.1111, "C") == "70 F = 21.11 C");

Console.WriteLine(failures == 0 ? "All checks passed." : $"{failures} check(s) failed.");
return failures == 0 ? 0 : 1;

static bool Throws(Action action)
{
    try { action(); return false; }
    catch (ArgumentException) { return true; }
}
