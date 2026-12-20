from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import Idea, IdeaComment, IdeaLike, IdeaStatus
from apps.notifications.models import Notification

User = get_user_model()


class IdeaSocialInteractionTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="idea-social-owner", password="StrongPass123!")
        self.member = User.objects.create_user(username="idea-social-member", password="StrongPass123!")
        self.outsider = User.objects.create_user(username="idea-social-outsider", password="StrongPass123!")
        self.idea = Idea.objects.create(
            owner=self.owner,
            title="ایده عمومی",
            summary="خلاصه ایده",
            description="توضیحات کامل ایده",
            status=IdeaStatus.PUBLISHED,
            visibility="public",
        )
        self.private_idea = Idea.objects.create(
            owner=self.owner,
            title="ایده خصوصی",
            summary="خلاصه خصوصی",
            description="توضیحات خصوصی",
            visibility="private",
        )
        self.comments_url = f"/api/v1/ideas/{self.idea.public_id}/comments/"

    def test_authenticated_user_can_comment_on_public_idea(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(
            self.comments_url,
            {"body": "ایده جالبی است"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        comment = IdeaComment.objects.get(idea=self.idea)
        self.assertEqual(comment.author, self.member)
        self.assertIsNone(comment.parent)
        notification = Notification.objects.get(recipient=self.owner)
        self.assertEqual(notification.notification_type, Notification.Type.IDEA)
        self.assertEqual(notification.target_id, str(comment.public_id))

    def test_comment_replies_are_limited_to_one_level(self):
        root = IdeaComment.objects.create(idea=self.idea, author=self.owner, body="دیدگاه اصلی")
        reply = self.client.post(
            self.comments_url,
            {"body": "پاسخ اول", "parent_id": str(root.public_id)},
            format="json",
        )
        self.assertEqual(reply.status_code, 401)
        self.client.force_authenticate(self.member)
        reply = self.client.post(
            self.comments_url,
            {"body": "پاسخ اول", "parent_id": str(root.public_id)},
            format="json",
        )
        self.assertEqual(reply.status_code, 201)
        child = IdeaComment.objects.get(idea=self.idea, author=self.member)
        nested = self.client.post(
            self.comments_url,
            {"body": "پاسخ تو در تو", "parent_id": str(child.public_id)},
            format="json",
        )
        self.assertEqual(nested.status_code, 400)

    def test_private_unpublished_idea_is_not_visible_to_other_users(self):
        self.client.force_authenticate(self.member)
        response = self.client.get(
            f"/api/v1/ideas/{self.private_idea.public_id}/comments/"
        )
        self.assertEqual(response.status_code, 404)

    def test_comments_can_be_listed_with_replies(self):
        root = IdeaComment.objects.create(idea=self.idea, author=self.owner, body="دیدگاه اصلی")
        IdeaComment.objects.create(idea=self.idea, author=self.member, parent=root, body="پاسخ")
        self.client.force_authenticate(self.member)
        response = self.client.get(self.comments_url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(len(response.data["results"][0]["replies"]), 1)

    def test_comment_can_be_deleted_by_author_or_idea_owner(self):
        comment = IdeaComment.objects.create(idea=self.idea, author=self.member, body="دیدگاه")
        self.client.force_authenticate(self.outsider)
        forbidden = self.client.delete(
            f"/api/v1/ideas/{self.idea.public_id}/comments/{comment.public_id}/"
        )
        self.assertEqual(forbidden.status_code, 403)
        self.client.force_authenticate(self.owner)
        deleted = self.client.delete(
            f"/api/v1/ideas/{self.idea.public_id}/comments/{comment.public_id}/"
        )
        self.assertEqual(deleted.status_code, 200)
        comment.refresh_from_db()
        self.assertTrue(comment.is_deleted)
        self.assertEqual(comment.body, "")

    def test_like_toggle_is_idempotent_and_owner_cannot_like_own_idea(self):
        self.client.force_authenticate(self.member)
        first = self.client.post(f"/api/v1/ideas/{self.idea.public_id}/like/", {}, format="json")
        self.assertEqual(first.status_code, 201)
        self.assertTrue(IdeaLike.objects.filter(idea=self.idea, user=self.member).exists())
        self.assertTrue(Notification.objects.filter(recipient=self.owner, target_type="idea").exists())
        second = self.client.post(f"/api/v1/ideas/{self.idea.public_id}/like/", {}, format="json")
        self.assertEqual(second.status_code, 200)
        self.assertFalse(IdeaLike.objects.filter(idea=self.idea, user=self.member).exists())

        self.client.force_authenticate(self.owner)
        own = self.client.post(f"/api/v1/ideas/{self.idea.public_id}/like/", {}, format="json")
        self.assertEqual(own.status_code, 403)
