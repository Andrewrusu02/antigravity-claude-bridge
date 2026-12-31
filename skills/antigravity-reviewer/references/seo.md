# SEO check

For public pages only. Copy the lines that match into the review prompt, under `ALSO CHECK`.

- Each public page has its own title and description, made from its data, not a shared fallback.
- The main text, headings and metadata are in the first HTML response, not only added later by a script.
- Public pages are not blocked by `robots.txt` or an inherited `noindex`. Test sites and private pages are not indexable.
- A page that must leave the index uses `noindex` and is not blocked in `robots.txt`, or the tag is never read.
- Canonical links are absolute, point to the final address and leave out tracking parameters.
- A missing page returns 404, not 200 with an error text. A moved page returns 301 or 308.
- Links and page numbers are real `<a href>` addresses, not click handlers.
- Language versions link to each other with `hreflang`, and the `lang` attribute is right.
- Structured data and social tags match what the page shows, and use absolute addresses.
- New pages are linked from somewhere, and are in the sitemap if there is one.
