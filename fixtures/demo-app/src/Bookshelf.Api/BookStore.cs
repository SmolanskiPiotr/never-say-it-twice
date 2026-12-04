namespace Bookshelf.Api;

/// <summary>An in-memory store. The SQL in migrations/ describes the real schema.</summary>
public sealed class BookStore
{
    private readonly List<Book> _books = new();
    private readonly object _gate = new();

    public IReadOnlyList<Book> All()
    {
        lock (_gate)
        {
            return _books.OrderBy(b => b.Title, StringComparer.OrdinalIgnoreCase).ToList();
        }
    }

    public Book Add(string title, string author, string? isbn, DateTime nowUtc)
    {
        if (string.IsNullOrWhiteSpace(title)) throw new ArgumentException("Title is required.", nameof(title));
        lock (_gate)
        {
            var book = new Book(_books.Count + 1, title.Trim(), author.Trim(), isbn, nowUtc);
            _books.Add(book);
            return book;
        }
    }
}
