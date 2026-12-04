namespace Bookshelf.Api;

public sealed record Book(int Id, string Title, string Author, string? Isbn, DateTime AddedUtc);
