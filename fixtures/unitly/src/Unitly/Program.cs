using System.Globalization;
using Unitly;
using Unitly.Output;

if (args.Length != 3 || !double.TryParse(args[0], NumberStyles.Float, CultureInfo.InvariantCulture, out var value))
{
    Console.Error.WriteLine("usage: unitly <value> <from> <to>    e.g. unitly 12.5 in mm");
    return 2;
}

try
{
    var result = Converter.Convert(value, args[1], args[2]);
    Console.WriteLine(TextLine.Format(value, args[1], result, args[2]));
    return 0;
}
catch (ArgumentException e)
{
    Console.Error.WriteLine($"unitly: {e.Message}");
    return 1;
}
