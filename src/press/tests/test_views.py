__copyright__ = "Copyright 2025 Birkbeck, University of London"
__author__ = "Open Library of Humanities"
__license__ = "AGPL v3"
__maintainer__ = "Open Library of Humanities"

from unittest.mock import patch

from bs4 import BeautifulSoup
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from core import models as core_models
from press import views as press_views
from utils.testing import helpers


class PressViewTestsWithData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.press = helpers.create_press()
        cls.journal_one, cls.journal_two = helpers.create_journals()
        cls.press_manager = helpers.create_user(
            username="rcuaekqhrswerhrttydo@example.org",
        )
        cls.press_manager.is_active = True
        cls.press_manager.is_staff = True
        cls.press_manager.save()


class URLWithReturnTests(PressViewTestsWithData):
    @override_settings(URL_CONFIG="domain")
    def test_press_nav_account_links_do_not_have_return(self):
        """
        Check that the url_with_return tag has *not* been used
        in the site nav links for login and registration.
        """
        response = self.client.get(
            "/",
            SERVER_NAME=self.press.domain,
        )
        content = response.content.decode()
        self.assertNotIn("/login/?next=", content)
        self.assertNotIn("/register/step/1/?next=", content)


@override_settings(URL_CONFIG="domain")
class JournalFooterLogoTests(PressViewTestsWithData):
    def get_footer(self, theme):
        response = self.client.get(
            "/",
            data={"theme": theme},
            SERVER_NAME=self.journal_one.domain,
        )
        self.assertEqual(response.status_code, 200)
        return BeautifulSoup(response.content, "html.parser").find("footer")

    def test_raster_press_logo_links_to_press(self):
        self.press.thumbnail_image = core_models.File.objects.create(
            uuid_filename="logo.png",
        )
        self.press.save()

        for theme in ("OLH", "clean", "material"):
            with self.subTest(theme=theme):
                footer = self.get_footer(theme)
                link = footer.find("a", href=self.press.site_url())
                self.assertIsNotNone(link)
                image = link.find("img")
                self.assertEqual(image["src"], reverse("press_cover_download"))
                self.assertEqual(image["alt"], self.press.name)

    @patch(
        "press.models.Press.press_cover",
        return_value="static/common/img/sample/janeway.svg",
    )
    def test_svg_press_logo_links_to_press(self, press_cover):
        self.press.thumbnail_image = core_models.File.objects.create(
            uuid_filename="logo.svg",
        )
        self.press.save()

        for theme in ("OLH", "clean", "material"):
            with self.subTest(theme=theme):
                footer = self.get_footer(theme)
                link = footer.find("a", href=self.press.site_url())
                self.assertIsNotNone(link)
                self.assertIsNotNone(link.find("svg"))

    def test_journal_override_takes_precedence(self):
        self.press.thumbnail_image = core_models.File.objects.create(
            uuid_filename="logo.png",
        )
        self.press.save()
        self.journal_one.press_image_override = "override.png"
        self.journal_one.save()

        for theme in ("OLH", "clean", "material"):
            with self.subTest(theme=theme):
                footer = self.get_footer(theme)
                self.assertIsNotNone(
                    footer.find("img", src=self.journal_one.press_image_override.url)
                )
                self.assertIsNone(footer.find("a", href=self.press.site_url()))
