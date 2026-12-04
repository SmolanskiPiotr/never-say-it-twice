using Bookshelf.Api;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSingleton<BookStore>();
var app = builder.Build();

app.MapGet("/health", () => Results.Ok("ok"));
app.MapGet("/books", (BookStore store) => store.All());
app.MapPost("/books", (NewBook input, BookStore store) =>
{
    var book = store.Add(input.Title, input.Author, input.Isbn, DateTime.UtcNow);
    return Results.Created($"/books/{book.Id}", book);
});
app.MapGet("/catalogue", (BookStore store) => Results.Content(CataloguePage.Render(store.All()), "text/html"));

app.Run();

public sealed record NewBook(string Title, string Author, string? Isbn);
