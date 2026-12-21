import os
import sys
from datetime import datetime

# Configuration file for the Sphinx documentation builder.
# https://www.sphinx-doc.org/en/master/usage/configuration.html

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC_DIR = os.path.join(ROOT_DIR, "src")
sys.path.insert(0, SRC_DIR)

# -- Project information -----------------------------------------------------

project = "RapidPrototyper"
author = "Trushant Adeshara"
copyright = f"{datetime.now().year}, {author}"
github_user = "trushant05"
repo_slug = "rapidprototyper"
repo_url = f"https://github.com/{github_user}/{repo_slug}"

version_file = os.path.join(ROOT_DIR, "VERSION")
if os.path.exists(version_file):
    with open(version_file, encoding="utf-8") as f:
        full_version = f.read().strip()
        version = ".".join(full_version.split(".")[:3])
else:
    version = "0.1.0"
release = version

# -- General configuration ---------------------------------------------------

extensions = [
    "autodocsumm",
    "myst_parser",
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",
    "sphinx.ext.napoleon",
    "sphinx.ext.todo",
    "sphinx.ext.githubpages",
    "sphinx.ext.mathjax",
    "sphinx.ext.intersphinx",
    "sphinx.ext.viewcode",
    "sphinxemoji.sphinxemoji",
    "sphinxcontrib.bibtex",
    "sphinxcontrib.mermaid",
    "sphinx_copybutton",
    "sphinx_design",
    "sphinx_togglebutton",
]

# MyST Markdown configuration
myst_enable_extensions = [
    "colon_fence",
    "deflist",
    "fieldlist",
    "tasklist",
    "attrs_inline",
    "attrs_block",
    "substitution",
    "dollarmath",
    "amsmath",
]
myst_heading_anchors = 3

# Dark-first Mermaid rendering (sphinxcontrib-mermaid 2.x config)
mermaid_height = "auto"
mermaid_dark_theme = "dark"
mermaid_light_theme = "neutral"
mermaid_fullscreen = True
mermaid_init_config = {
    "startOnLoad": False,
    "flowchart": {
        "curve": "basis",
        "nodeSpacing": 34,
        "rankSpacing": 46,
        "padding": 16,
        "htmlLabels": True,
        "useMaxWidth": True,
    },
    "sequence": {
        "mirrorActors": False,
        "useMaxWidth": True,
    },
    "themeVariables": {
        "fontFamily": "Inter, -apple-system, BlinkMacSystemFont, sans-serif",
        "fontSize": "17px",
    },
}

# MathJax configuration
mathjax3_config = {
    "tex": {
        "inlineMath": [["\\(", "\\)"], ["$", "$"]],
        "displayMath": [["\\[", "\\]"], ["$$", "$$"]],
    },
}

source_suffix = {
    ".md": "markdown",
    ".rst": "restructuredtext",
}

root_doc = "index"

# Autodoc / Autosummary configuration
autodoc_typehints = "signature"
autoclass_content = "class"
autodoc_class_signature = "separated"
autodoc_member_order = "bysource"
autodoc_inherit_docstrings = True
autosummary_generate = True
autosummary_generate_overwrite = False
autodoc_default_options = {
    "autosummary": True,
}

# Copybutton: strip common prompts automatically
copybutton_prompt_text = r">>> |\.\.\. |\$ |In \[\d*\]: | {2,5}\.\.\.: "
copybutton_prompt_is_regexp = True

# BibTeX configuration
bibtex_bibfiles = ["source/_static/refs.bib"]

# Modern sphinx-design card directives (no legacy ^^^/+++ separators)
sd_card_legacy_separators = False

templates_path = ["_templates"]

exclude_patterns = [
    "_build",
    "Thumbs.db",
    ".DS_Store",
    "README.md",
]

language = "en"

# -- Syntax highlighting -----------------------------------------------------

pygments_style = "default"
pygments_dark_style = "github-dark"

# -- Options for HTML output -------------------------------------------------

html_title = f"{project} Documentation"
html_short_title = project
html_theme = "sphinx_book_theme"
html_logo = "source/_static/images/logo.svg"
html_favicon = "source/_static/images/logo.svg"
html_show_copyright = True
html_show_sphinx = False
html_last_updated_fmt = "%b %d, %Y"

# Default to pure-black dark mode on first visit (light toggle still available)
html_context = {
    "default_mode": "dark",
}

html_static_path = ["source/_static"]
html_css_files = [
    "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap",
    "css/custom.css",
]
html_js_files = [
    "js/responsive-nav.js",
    "js/mermaid-interactive.js",
]

html_theme_options = {
    "path_to_docs": "docs/",
    "repository_url": repo_url,
    "repository_branch": "main",
    "use_repository_button": True,
    "use_issues_button": True,
    "use_edit_page_button": True,
    "use_download_button": True,
    "use_fullscreen_button": True,
    "use_sidenotes": True,
    "collapse_navigation": False,
    "navigation_depth": 3,
    "show_toc_level": 2,
    "home_page_in_toc": True,
    "logo": {
        "text": project,
        "image_dark": "source/_static/images/logo.svg",
        "image_light": "source/_static/images/logo.svg",
    },
    "icon_links": [
        {
            "name": "GitHub",
            "url": repo_url,
            "icon": "fa-brands fa-github",
            "type": "fontawesome",
        },
        {
            "name": "Issues",
            "url": f"{repo_url}/issues",
            "icon": "fa-solid fa-circle-dot",
            "type": "fontawesome",
        },
    ],
    "icon_links_label": "Project Links",
}

html_sidebars = {
    "**": [
        "navbar-logo.html",
        "icon-links.html",
        "search-button-field.html",
        "versioning.html",
        "sbt-sidebar-nav.html",
    ]
}
