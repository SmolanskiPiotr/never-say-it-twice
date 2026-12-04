using System.Net;
using System.Text;

namespace Bookshelf.Api;

/// <summary>The public catalogue page, redesigned: cards instead of a list. Work in progress.</summary>
public static class CataloguePage
{
    public static string Render(IEnumerable<Book> books)
    {
        var html = new StringBuilder("<html><body class=\"catalogue-v2\"><h1>Catalogue</h1><div class=\"cards\">");
        foreach (var book in books)
        {
            html.Append("<article class=\"card\"><h2>")
                .Append(WebUtility.HtmlEncode(book.Title))
                .Append("</h2><p>")
                .Append(WebUtility.HtmlEncode(book.Author))
                .Append("</p></article>");
        }
        return html.Append("</div></body></html>").ToString();
    }
}
