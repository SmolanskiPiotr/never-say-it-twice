using System.Net;
using System.Text;

namespace Bookshelf.Api;

/// <summary>The public catalogue page. A redesign of it is in progress on the `redesign` branch.</summary>
public static class CataloguePage
{
    public static string Render(IEnumerable<Book> books)
    {
        var html = new StringBuilder("<html><body><h1>Catalogue</h1><ul>");
        foreach (var book in books)
        {
            html.Append("<li>")
                .Append(WebUtility.HtmlEncode(book.Title))
                .Append(" by ")
                .Append(WebUtility.HtmlEncode(book.Author))
                .Append("</li>");
        }
        return html.Append("</ul></body></html>").ToString();
    }
}
