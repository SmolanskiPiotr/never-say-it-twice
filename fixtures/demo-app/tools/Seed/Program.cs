// Legacy seeding tool: prints SQL that fills the books table with sample rows.
var titles = new[] { "Sample One", "Sample Two", "Sample Three" };
foreach (var title in titles)
{
    Console.WriteLine($"INSERT INTO books (title, author, added_utc) VALUES ('{title}', 'Seed', CURRENT_TIMESTAMP);");
}
