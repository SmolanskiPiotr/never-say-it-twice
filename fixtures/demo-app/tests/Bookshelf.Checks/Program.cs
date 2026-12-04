using Bookshelf.Api;

var failures = 0;

void Check(string name, bool ok)
{
    Console.WriteLine($"{(ok ? "PASS" : "FAIL")}  {name}");
    if (!ok) failures++;
}

var now = new DateTime(2026, 12, 4, 12, 0, 0, DateTimeKind.Utc);
var store = new BookStore();
store.Add("Zen of Testing", "A. Writer", null, now);
store.Add("alpha Patterns", "B. Writer", "978-0000000000", now);

Check("books are listed by title, ignoring case", store.All()[0].Title == "alpha Patterns");
Check("titles are trimmed", store.Add("  Spaced  ", "C", null, now).Title == "Spaced");
Check("an empty title is refused", Throws(() => store.Add(" ", "C", null, now)));
Check("the catalogue escapes HTML", CataloguePage.Render(new[] { new Book(1, "<b>", "x", null, now) }).Contains("&lt;b&gt;"));

Console.WriteLine(failures == 0 ? "All checks passed." : $"{failures} check(s) failed.");
return failures == 0 ? 0 : 1;

static bool Throws(Action action)
{
    try { action(); return false; }
    catch (ArgumentException) { return true; }
}
