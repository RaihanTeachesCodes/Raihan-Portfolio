"""Clean HTML from the visual editor before it is stored, so a post can only contain safe markup."""
import re

import nh3

ALLOWED_TAGS = {
    "p", "br", "h2", "h3", "h4", "strong", "b", "em", "i", "u", "s",
    "a", "ul", "ol", "li", "blockquote", "pre", "code", "img", "hr",
}
ALLOWED_ATTRIBUTES = {
    "a": {"href", "title", "target"},
    "img": {"src", "alt"},
}


def clean_html(html: str) -> str:
    html = (html or "").replace("&nbsp;", " ").replace(" ", " ")
    html = nh3.clean(
        html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        url_schemes={"http", "https", "mailto"},
        link_rel="noopener noreferrer",
    )
    # The editor leaves an empty paragraph when the post is blank.
    return "" if re.fullmatch(r"\s*(<p>\s*(<br>)?\s*</p>\s*)*", html) else html.strip()
