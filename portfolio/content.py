"""What the admin can edit. Forms and saving are generated from these definitions."""


def F(name, label, type="text", help="", required=False, placeholder="", shape=None):
    """A form field. `shape` (image fields) names an entry in media.SHAPES: the spot the image appears in."""
    return {"name": name, "label": label, "type": type, "help": help,
            "required": required, "placeholder": placeholder, "shape": shape}


# ---- site-wide text and pictures (stored in the settings table) ----
SETTINGS_GROUPS = [
    ("Homepage", [
        F("full_name", "Your name", required=True),
        F("role", "Headline / role", required=True),
        F("hero_summary", "Short intro", "textarea"),
        F("hero_photo", "Homepage photo", "image", shape="hero"),
        F("companies_heading", "Heading above company logos"),
    ]),
    ("About page", [
        F("about_intro", "Intro under 'About Me'", "textarea"),
        F("about_photo", "About photo", "image", shape="about"),
        F("about_heading", "Big statement", "textarea",
          help="Wrap words in *stars* to highlight them, e.g. turning *business requirements* into ..."),
        F("about_body", "About text", "richtext"),
        F("resume_heading", "Experience section heading"),
        F("resume_intro", "Experience section intro", "textarea"),
        F("expertise_heading", "Expertise section heading"),
        F("expertise_intro", "Expertise section intro", "textarea"),
    ]),
    ("Projects, blog and contact pages", [
        F("projects_intro", "Projects page intro", "textarea"),
        F("blog_heading", "Blog page heading", help="Also used in the menu."),
        F("blog_intro", "Blog page intro", "textarea"),
        F("author_photo", "Your photo in the blog sidebar", "image", shape="avatar"),
        F("author_bio", "Short bio in the blog sidebar", "textarea"),
        F("contact_heading", "Contact page heading"),
        F("contact_intro", "Contact page intro", "textarea"),
    ]),
    ("Call to action (bottom of every page)", [
        F("cta_heading", "Heading"),
        F("cta_text", "Text", "textarea"),
        F("cta_button", "Button label"),
    ]),
    ("Contact details", [
        F("email", "Email"),
        F("phone", "Phone", help="Shown as written; the call link uses just the digits."),
        F("location", "Location"),
        F("linkedin_url", "LinkedIn URL", "url"),
        F("github_url", "GitHub URL", "url"),
        F("formspree_url", "Contact form endpoint (Formspree)", "url",
          help="Where the contact form sends messages."),
    ]),
    ("Site name and search engines", [
        F("brand_name", "Site name (top left)", required=True),
        F("page_title", "Browser tab title", required=True),
        F("meta_description", "Search description", "textarea"),
        F("meta_keywords", "Search keywords"),
    ]),
]

SETTINGS_FIELDS = {f["name"]: f for _, fields in SETTINGS_GROUPS for f in fields}


# ---- lists of things (one table each) ----
COLLECTIONS = {
    "posts": {
        "label": "Blog posts", "singular": "blog post",
        "order": "published_at DESC, id DESC",
        "columns": [("title", "Title"), ("category", "Category"), ("published_at", "Date"), ("published", "Live")],
        "view": "/blog/{slug}",
        "fields": [
            F("title", "Title", required=True),
            F("slug", "Web address", "slug", help="Leave empty to make one from the title."),
            F("excerpt", "Summary", "textarea", help="Shown under the title at the top of the post."),
            F("cover", "Cover image", "image", shape="blog"),
            F("body", "Post", "richtext"),
            F("category", "Category", placeholder="Career"),
            F("eyebrow", "Small heading in the blog list", placeholder="CloudNow Solutions"),
            F("tags", "Tags", help="Separate with commas."),
            F("published_at", "Date", "date"),
            F("published", "Published (visible on the site)", "checkbox"),
        ],
    },
    "projects": {
        "label": "Projects", "singular": "project",
        "order": "sort_order, id",
        "columns": [("title", "Title"), ("category", "Category"), ("featured", "On homepage"), ("published", "Live")],
        "view": "/projects/{slug}",
        "fields": [
            F("title", "Title", required=True),
            F("slug", "Web address", "slug", help="Leave empty to make one from the title."),
            F("category", "Category", placeholder="Cloud Migration"),
            F("summary", "Summary", "textarea", help="Shown under the title on the project page."),
            F("cover", "Cover image", "image", shape="project"),
            F("body", "Description", "richtext",
              help="If empty, clicking the project just enlarges the cover image."),
            F("gallery", "Gallery images", "images", shape="gallery"),
            F("year", "Year"),
            F("client", "Client"),
            F("services", "Services"),
            F("project_type", "Project type"),
            F("link_url", "Link (GitHub, live demo...)", "url"),
            F("sort_order", "Position", "number", help="Lower numbers come first."),
            F("featured", "Show on homepage", "checkbox"),
            F("published", "Published (visible on the site)", "checkbox"),
        ],
    },
    "experience": {
        "label": "Experience & education", "singular": "entry",
        "order": "sort_order, id",
        "columns": [("org", "Organisation"), ("role", "Role"), ("date_range", "Dates")],
        "fields": [
            F("org", "Organisation", required=True),
            F("role", "Role / degree"),
            F("date_range", "Dates", placeholder="Feb 2025 - Present"),
            F("description", "Description", "textarea"),
            F("sort_order", "Position", "number", help="Lower numbers come first."),
        ],
    },
    "stats": {
        "label": "About-page numbers", "singular": "number",
        "order": "sort_order, id",
        "columns": [("number", "Number"), ("label", "Label")],
        "fields": [
            F("number", "Number", "number", required=True, help="Shown with a + after it."),
            F("label", "Label", required=True, placeholder="Years Of Experience"),
            F("sort_order", "Position", "number", help="Lower numbers come first."),
        ],
    },
    "expertise": {
        "label": "Core expertise", "singular": "expertise",
        "order": "sort_order, id",
        "columns": [("title", "Title")],
        "fields": [
            F("title", "Title", required=True),
            F("description", "Description", "textarea"),
            F("icon", "Icon", help="A Remix Icon name, e.g. ri-cloud-line (see remixicon.com)."),
            F("sort_order", "Position", "number", help="Lower numbers come first."),
        ],
    },
    "logos": {
        "label": "Company logos", "singular": "logo",
        "order": "sort_order, id",
        "columns": [("name", "Company")],
        "fields": [
            F("name", "Company name", required=True),
            F("image", "Logo", "image", required=True, shape="logo",
              help="Empty borders are trimmed automatically. PNG with a transparent background looks best."),
            F("tile", "Show on a white tile", "checkbox",
              help="Set automatically when you upload: on for dark logos and logos with a white background."),
            F("sort_order", "Position", "number", help="Lower numbers come first."),
        ],
    },
}
