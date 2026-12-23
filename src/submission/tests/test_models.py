__copyright__ = "Copyright 2025 Birkbeck, University of London"
__author__ = "Open Library of Humanities"
__license__ = "AGPL v3"
__maintainer__ = "Open Library of Humanities"

from unittest.mock import patch

from django.db import IntegrityError
from django.test import TestCase
from django.utils import timezone

from core import forms as core_forms
from core import models as core_models
from core import workflow as core_workflow
from submission import models
from utils.testing import helpers
from workflow import logic as workflow_logic


class FrozenAuthorModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.press = helpers.create_press()
        cls.journal_one, cls.journal_two = helpers.create_journals()
        cls.article_one = helpers.create_article(cls.journal_one)
        cls.frozen_author = models.FrozenAuthor.objects.create(
            article=cls.article_one,
            name_prefix="Dr.",
            first_name="S.",
            middle_name="Bella",
            last_name="Rogers",
            name_suffix="Esq.",
        )

    def test_full_name(self):
        self.assertEqual("Dr. S. Bella Rogers Esq.", self.frozen_author.full_name())

    def test_credits(self):
        self.frozen_author.add_credit("conceptualization")
        self.assertEqual(
            self.frozen_author.credits.first().get_role_display(),
            "Conceptualization",
        )


class CreditRecordTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.press = helpers.create_press()
        cls.journal_one, cls.journal_two = helpers.create_journals()
        cls.article_one = helpers.create_article(cls.journal_one)
        cls.frozen_author_one = helpers.create_frozen_author(cls.article_one)

    def test_article_authors_and_credits_for_frozen_author(self):
        role = self.frozen_author_one.add_credit("writing-original-draft")
        expected_frozen_authors = [
            fa for fa, _ in self.article_one.authors_and_credits().items()
        ]
        self.assertEqual(expected_frozen_authors, [self.frozen_author_one])
        expected_roles = [
            roles for _, roles in self.article_one.authors_and_credits().items()
        ]
        self.assertEqual(expected_roles[0].first(), role)


class WorkflowRollbackTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.press = helpers.create_press()
        cls.journal_one, cls.journal_two = helpers.create_journals()
        core_workflow.create_default_workflow(cls.journal_one)
        cls.review_element = core_models.WorkflowElement.objects.get(
            journal=cls.journal_one,
            element_name="review",
        )
        cls.copyediting_element = core_models.WorkflowElement.objects.get(
            journal=cls.journal_one,
            element_name="copyediting",
        )

    def test_rollback_to_review_clears_decision_dates(self):
        article = helpers.create_article(self.journal_one)
        article.stage = models.STAGE_UNDER_REVIEW
        article.save()
        core_models.WorkflowLog.objects.create(
            article=article,
            element=self.review_element,
        )
        article.stage = models.STAGE_ACCEPTED
        article.date_accepted = timezone.now()
        article.save()
        article.stage = models.STAGE_EDITOR_COPYEDITING
        article.save()
        core_models.WorkflowLog.objects.create(
            article=article,
            element=self.copyediting_element,
        )

        workflow_logic.move_to_stage(
            article.stage,
            models.STAGE_UNASSIGNED,
            article,
        )

        article.refresh_from_db()
        self.assertEqual(article.stage, models.STAGE_UNDER_REVIEW)
        self.assertIsNone(article.date_accepted)
        self.assertIsNone(article.date_declined)


class WorkflowNotificationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.press = helpers.create_press()
        cls.journal, cls.other_journal = helpers.create_journals()
        cls.recipient = helpers.create_editor(cls.journal)
        cls.other_recipient = helpers.create_editor(
            cls.other_journal, email="other-editor@example.com"
        )
        cls.article = helpers.create_article(
            cls.journal, stage=models.STAGE_EDITOR_COPYEDITING
        )
        cls.copyediting = cls.journal.workflow().elements.get(
            element_name="copyediting"
        )
        cls.typesetting = cls.journal.workflow().elements.get(element_name="typesetting")
        cls.other_typesetting = cls.other_journal.workflow().elements.get(
            element_name="typesetting"
        )
        cls.notification = core_models.WorkflowNotification.objects.create(
            element=cls.typesetting,
            user=cls.recipient,
            direction=core_models.WorkflowNotification.ENTER,
        )

    @patch("utils.notify_plugins.notify_email.send_email")
    def test_entering_and_leaving_workflow_elements(self, send_email):
        core_models.WorkflowNotification.objects.create(
            element=self.copyediting,
            user=self.recipient,
            direction=core_models.WorkflowNotification.LEAVE,
            template="Article {{ article_id }} left {{ stage_from }}",
        )
        core_models.WorkflowNotification.objects.create(
            element=self.other_typesetting,
            user=self.other_recipient,
            direction=core_models.WorkflowNotification.ENTER,
        )
        with self.captureOnCommitCallbacks(execute=True):
            self.article.stage = models.STAGE_TYPESETTING_PLUGIN
            self.article.save()

        self.assertEqual(send_email.call_count, 2)
        bodies = [call.args[2] for call in send_email.call_args_list]
        self.assertIn(
            f"Article {self.article.pk} left {models.STAGE_EDITOR_COPYEDITING}", bodies
        )
        self.assertTrue(any(self.article.title in body for body in bodies))
        for call in send_email.call_args_list:
            self.assertEqual(call.args[1], self.recipient.email)

    @patch("utils.notify_plugins.notify_email.send_email")
    def test_no_notification_within_element_or_on_unchanged_save(self, send_email):
        core_models.WorkflowNotification.objects.create(
            element=self.copyediting,
            user=self.recipient,
            direction=core_models.WorkflowNotification.LEAVE,
        )
        with self.captureOnCommitCallbacks(execute=True):
            self.article.stage = models.STAGE_AUTHOR_COPYEDITING
            self.article.save()
            self.article.save()
        send_email.assert_not_called()

    @patch("utils.notify_plugins.notify_email.send_email")
    def test_inactive_element_does_not_notify(self, send_email):
        self.journal.workflow().elements.remove(self.typesetting)
        with self.captureOnCommitCallbacks(execute=True):
            self.article.stage = models.STAGE_TYPESETTING_PLUGIN
            self.article.save()
        send_email.assert_not_called()

    def test_form_limits_choices_to_journal(self):
        form = core_forms.WorkflowNotificationForm(
            {
                "element": self.other_typesetting.pk,
                "user": self.other_recipient.pk,
                "direction": core_models.WorkflowNotification.ENTER,
                "template": self.notification.template,
            },
            journal=self.journal,
        )
        self.assertFalse(form.is_valid())
        self.assertIn("element", form.errors)
        self.assertIn("user", form.errors)

    @patch("utils.notify_plugins.notify_email.send_email")
    def test_edited_template_is_used(self, send_email):
        form = core_forms.WorkflowNotificationForm(
            {
                "element": self.typesetting.pk,
                "user": self.recipient.pk,
                "direction": core_models.WorkflowNotification.ENTER,
                "template": "New article for typesetting: {{ article_title }}",
            },
            journal=self.journal,
            instance=self.notification,
        )
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        with self.captureOnCommitCallbacks(execute=True):
            self.article.stage = models.STAGE_TYPESETTING_PLUGIN
            self.article.save()
        self.assertEqual(
            send_email.call_args.args[2],
            f"New article for typesetting: {self.article.title}",
        )
