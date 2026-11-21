from django.shortcuts import resolve_url
from django.test import TestCase

from ..base import ArticleWebTestUtils
from ..base import RequireRootArticleMixin
from ..base import TestBase


class SearchBoxTests(RequireRootArticleMixin, ArticleWebTestUtils, TestBase):
    """Every page offers exactly one search box: the breadcrumb one on article
    pages, the header one everywhere else."""

    def count_search_boxes(self, response):
        return response.content.decode().count('name="q"')

    def test_article_page(self):
        response = self.get_by_path("")
        self.assertEqual(self.count_search_boxes(response), 1)
        self.assertContains(response, "Search from current article...")

    def test_page_without_breadcrumbs(self):
        response = self.client.get(resolve_url("wiki:login"))
        self.assertEqual(self.count_search_boxes(response), 1)
        self.assertContains(response, "Search whole wiki...")

    def test_search_results_page_has_only_its_own_form(self):
        response = self.client.get(resolve_url("wiki:search"), {"q": "root"})
        self.assertEqual(self.count_search_boxes(response), 1)


class MissingRootSearchBoxTests(TestCase):
    def test_missing_root(self):
        response = self.client.get(resolve_url("wiki:root_missing"))
        self.assertEqual(response.content.decode().count('name="q"'), 1)
