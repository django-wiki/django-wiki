from django.contrib import admin
from django.contrib.admin.utils import lookup_field
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import RequestFactory
from django.test.utils import CaptureQueriesContext
from wiki import models

from ..base import ArticleTestBase


class AdminChangelistTests(ArticleTestBase):
    def setUp(self):
        super().setUp()
        self.request = RequestFactory().get("/")
        self.request.user = self.superuser1
        self.counter = 0

    def render_changelist(self, model):
        model_admin = admin.site._registry[model]
        changelist = model_admin.get_changelist_instance(self.request)
        for obj in changelist.result_list:
            for name in model_admin.get_list_display(self.request):
                str(lookup_field(name, obj, model_admin)[2])

    def create_article(self):
        self.counter += 1
        user = get_user_model().objects.create_user(f"user{self.counter}")
        return models.URLPath.create_urlpath(
            self.root, f"article{self.counter}", user=user
        )

    def test_revision_changelist_queries(self):
        """The revision list does not run a query per user."""
        self.create_article()
        with CaptureQueriesContext(connection) as one_row:
            self.render_changelist(models.ArticleRevision)

        for _ in range(5):
            self.create_article()
        with CaptureQueriesContext(connection) as six_rows:
            self.render_changelist(models.ArticleRevision)
        self.assertEqual(len(six_rows), len(one_row))

    def test_urlpath_changelist_revision_queries(self):
        """The URL path list does not load the current revision per row."""

        def revision_queries(captured):
            return [
                q
                for q in captured
                if 'FROM "wiki_articlerevision"' in q["sql"]
            ]

        self.create_article()
        with CaptureQueriesContext(connection) as one_row:
            self.render_changelist(models.URLPath)

        for _ in range(5):
            self.create_article()
        with CaptureQueriesContext(connection) as six_rows:
            self.render_changelist(models.URLPath)
        self.assertEqual(
            len(revision_queries(six_rows)), len(revision_queries(one_row))
        )
