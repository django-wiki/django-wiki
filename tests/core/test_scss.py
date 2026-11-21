import os
import re
from unittest import mock

import django_libsass
from django.conf import settings
from django.contrib.staticfiles import finders
from django.template import Context
from django.template import Template
from django.test import override_settings
from django.test import SimpleTestCase

# The href is built from COMPRESS_URL rather than with {% static %}, so the
# manifest storage test does not need a manifest for the SCSS entry itself.
COMPRESS_TEMPLATE = (
    "{% load compress %}"
    "{% compress css %}"
    '<link type="text/x-scss" href="{{ href }}" rel="stylesheet">'
    "{% endcompress %}"
)

MANIFEST_STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "django.contrib.staticfiles.storage.ManifestStaticFilesStorage"
    },
}


class FontAwesomeFontPathTests(SimpleTestCase):
    """
    The Font Awesome webfont URLs in the compiled CSS must point at the
    wiki's own static files, whichever SCSS file compressor compiled.
    """

    def compile(self, path):
        html = Template(COMPRESS_TEMPLATE).render(
            Context({"href": settings.COMPRESS_URL + path})
        )
        href = re.search(r'href="([^"]+)"', html).group(1)
        self.assertTrue(href.startswith(settings.COMPRESS_URL), href)
        output = os.path.join(
            settings.COMPRESS_ROOT, href[len(settings.COMPRESS_URL) :]
        )
        with open(output, encoding="utf-8") as f:
            return f.read()

    def font_urls(self, css):
        urls = re.findall(r"url\(['\"]?([^'\")]*fa-solid-900[^'\")]*)", css)
        self.assertTrue(urls, "no fa-solid-900 url() in the compiled CSS")
        return urls

    def assertFontUrlsResolve(self, css, static_url=None):
        static_url = static_url or settings.STATIC_URL
        prefix = static_url + "wiki/font-awesome/webfonts/fa-solid-900"
        for url in self.font_urls(css):
            self.assertTrue(url.startswith(prefix), url)
            name = re.split(r"[?#]", url[len(static_url) :])[0]
            self.assertTrue(finders.find(name), url)

    def test_wiki_scss_entry(self):
        css = self.compile("wiki/wiki-bootstrap/wiki.scss")
        self.assertFontUrlsResolve(css)

    def test_project_scss_importing_wiki(self):
        css = self.compile("testdata/wiki-custom.scss")
        # the project's variable override took effect
        self.assertIn("#c0392b", css)
        self.assertFontUrlsResolve(css)

    # COMPRESS_URL is left alone: compressor's storage captures it once per
    # process, so overriding it here would leak into the other tests.
    @override_settings(STATIC_URL="https://cdn.example.com/static/")
    def test_cdn_static_url(self):
        css = self.compile("testdata/wiki-custom.scss")
        self.assertFontUrlsResolve(css, "https://cdn.example.com/static/")

    @override_settings(DEBUG=False, STORAGES=MANIFEST_STORAGES)
    def test_manifest_storage(self):
        # No manifest exists here, so looking up any file in it would raise.
        # The font directory must not be looked up at all.
        css = self.compile("testdata/wiki-custom.scss")
        self.assertFontUrlsResolve(css)

    def test_project_overrides_font_path(self):
        css = self.compile("testdata/wiki-custom-fonts.scss")
        for url in self.font_urls(css):
            self.assertTrue(
                url.startswith("https://fonts.example.com/fa/fa-solid-900"),
                url,
            )

    def test_without_static_function(self):
        # A project that replaced LIBSASS_CUSTOM_FUNCTIONS gets the relative
        # path, which is still right with wiki.scss as the entry.
        with mock.patch.object(django_libsass, "CUSTOM_FUNCTIONS", {}):
            css = self.compile("wiki/wiki-bootstrap/wiki.scss")
        self.assertFontUrlsResolve(css)
