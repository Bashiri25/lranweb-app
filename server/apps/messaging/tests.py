from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import CommunityGroup, Conversation, Message, Participant, CommunityGroupJoinRequest, CommunityGroupInvitation

User = get_user_model()


class CommunityGroupTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="group-owner", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="group-member", password="Strong-pass-928!")
        self.client.force_authenticate(self.owner)

    def test_user_can_create_group_and_become_first_member(self):
        response = self.client.post("/api/v1/messaging/community/groups/create/", {
            "title": "گروه برنامه‌نویسان",
            "description": "گفتگو درباره برنامه‌نویسی",
            "group_type": "professional",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        group = CommunityGroup.objects.get(conversation__public_id=response.data["public_id"])
        self.assertEqual(group.created_by, self.owner)
        self.assertEqual(group.description, "گفتگو درباره برنامه‌نویسی")
        self.assertTrue(Participant.objects.filter(conversation=group.conversation, user=self.owner).exists())

    def test_user_can_join_active_group(self):
        conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه عمومی",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        group = CommunityGroup.objects.create(conversation=conversation, created_by=self.owner)
        self.client.force_authenticate(self.member)
        response = self.client.post(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/join/", {}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Participant.objects.filter(conversation=conversation, user=self.member, is_active=True).exists())

    def test_inactive_group_cannot_be_joined(self):
        conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه بسته",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        group = CommunityGroup.objects.create(conversation=conversation, created_by=self.owner, is_active=False)
        self.client.force_authenticate(self.member)
        response = self.client.post(
            f"/api/v1/messaging/community/groups/{conversation.public_id}/join/", {}, format="json"
        )
        self.assertEqual(response.status_code, 404)
        self.assertFalse(Participant.objects.filter(conversation=conversation, user=self.member).exists())


class PersonalizedSuggestionsTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="suggest-user", password="Strong-pass-928!", city="کرج")
        self.client.force_authenticate(self.user)

    def test_suggestions_are_off_by_default(self):
        response = self.client.get("/api/v1/messaging/community/suggestions/")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["enabled"])
        self.assertEqual(response.data["groups"], [])

    def test_user_can_enable_and_disable_personalized_suggestions(self):
        update = self.client.patch("/api/v1/accounts/me/", {
            "allow_personalized_recommendations": True,
        }, format="json")
        self.assertEqual(update.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.allow_personalized_recommendations)

        disable = self.client.patch("/api/v1/accounts/me/", {
            "allow_personalized_recommendations": False,
        }, format="json")
        self.assertEqual(disable.status_code, 200)
        self.user.refresh_from_db()
        self.assertFalse(self.user.allow_personalized_recommendations)


class MessagePrivacyTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="message-owner", password="Strong-pass-928!")
        self.other = User.objects.create_user(username="message-other", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.owner, title="گفتگوی خصوصی",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)
        Message.objects.create(conversation=self.conversation, sender=self.owner, body="پیام محرمانه")

    def test_non_participant_cannot_read_messages(self):
        self.client.force_authenticate(self.other)
        response = self.client.get(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/"
        )
        self.assertEqual(response.status_code, 404)

    def test_participant_can_read_messages(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["results"]), 1)


class CommunityGroupInvitationTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="invite-owner", password="Strong-pass-928!")
        self.invited = User.objects.create_user(username="invite-target", password="Strong-pass-928!")
        self.other = User.objects.create_user(username="invite-other", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه دعوت خصوصی",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.group = CommunityGroup.objects.create(
            conversation=self.conversation, created_by=self.owner,
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)

    def test_owner_can_invite_and_invited_user_can_accept(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/invitations/",
            {"user_id": str(self.invited.public_id), "message": "خوش آمدی"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        invitation_id = response.data["public_id"]

        self.client.force_authenticate(self.invited)
        inbox = self.client.get("/api/v1/messaging/community/invitations/mine/")
        self.assertEqual(inbox.status_code, 200)
        self.assertEqual(len(inbox.data), 1)
        self.assertEqual(inbox.data[0]["group_title"], "گروه دعوت خصوصی")

        response = self.client.post(
            f"/api/v1/messaging/community/invitations/{invitation_id}/respond/",
            {"decision": "accept"}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Participant.objects.filter(
            conversation=self.conversation, user=self.invited, is_active=True
        ).exists())

    def test_non_owner_cannot_invite_or_read_private_messages(self):
        Message.objects.create(conversation=self.conversation, sender=self.owner, body="محرمانه")
        self.client.force_authenticate(self.other)
        invite = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/invitations/",
            {"user_id": str(self.invited.public_id)}, format="json",
        )
        self.assertEqual(invite.status_code, 403)
        messages = self.client.get(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/"
        )
        self.assertEqual(messages.status_code, 404)
        self.assertFalse(Participant.objects.filter(
            conversation=self.conversation, user=self.other
        ).exists())

    def test_invitation_cannot_be_accepted_by_another_user(self):
        self.client.force_authenticate(self.owner)
        created = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/invitations/",
            {"user_id": str(self.invited.public_id)}, format="json",
        )
        self.client.force_authenticate(self.other)
        response = self.client.post(
            f"/api/v1/messaging/community/invitations/{created.data['public_id']}/respond/",
            {"decision": "accept"}, format="json",
        )
        self.assertEqual(response.status_code, 404)
        self.assertFalse(Participant.objects.filter(
            conversation=self.conversation, user=self.other
        ).exists())


class CommunityGroupJoinRequestTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="request-owner", password="Strong-pass-928!")
        self.applicant = User.objects.create_user(username="request-applicant", password="Strong-pass-928!")
        self.other = User.objects.create_user(username="request-other", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه نیازمند تأیید",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.group = CommunityGroup.objects.create(
            conversation=self.conversation,
            created_by=self.owner,
            join_policy=CommunityGroup.JoinPolicy.APPROVAL,
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)

    def test_owner_can_approve_join_request(self):
        self.client.force_authenticate(self.applicant)
        created = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/join-requests/",
            {"message": "مایلم عضو شوم"}, format="json",
        )
        self.assertEqual(created.status_code, 201)
        self.assertFalse(Participant.objects.filter(
            conversation=self.conversation, user=self.applicant, is_active=True
        ).exists())

        self.client.force_authenticate(self.owner)
        inbox = self.client.get(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/join-requests/"
        )
        self.assertEqual(inbox.status_code, 200)
        self.assertEqual(len(inbox.data), 1)
        response = self.client.post(
            f"/api/v1/messaging/community/join-requests/{created.data['public_id']}/respond/",
            {"decision": "approve"}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Participant.objects.filter(
            conversation=self.conversation, user=self.applicant, is_active=True
        ).exists())

    def test_only_owner_can_review_join_requests(self):
        self.client.force_authenticate(self.applicant)
        created = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/join-requests/",
            {}, format="json",
        )
        self.client.force_authenticate(self.other)
        response = self.client.post(
            f"/api/v1/messaging/community/join-requests/{created.data['public_id']}/respond/",
            {"decision": "approve"}, format="json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Participant.objects.filter(
            conversation=self.conversation, user=self.applicant, is_active=True
        ).exists())

    def test_owner_can_reject_without_adding_member(self):
        self.client.force_authenticate(self.applicant)
        created = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/join-requests/",
            {}, format="json",
        )
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/messaging/community/join-requests/{created.data['public_id']}/respond/",
            {"decision": "reject"}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Participant.objects.filter(
            conversation=self.conversation, user=self.applicant, is_active=True
        ).exists())


class CommunityGroupInvitationListingTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="listing-owner", password="Strong-pass-928!")
        self.invited = User.objects.create_user(username="listing-invited", password="Strong-pass-928!")
        self.other = User.objects.create_user(username="listing-other", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه فهرست دعوت‌ها",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.group = CommunityGroup.objects.create(
            conversation=self.conversation, created_by=self.owner,
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)

    def test_owner_can_list_group_invitations(self):
        self.client.force_authenticate(self.owner)
        created = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/invitations/",
            {"user_id": str(self.invited.public_id)}, format="json",
        )
        self.assertEqual(created.status_code, 201)
        listed = self.client.get(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/invitations/"
        )
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.data), 1)
        self.assertEqual(listed.data[0]["user_id"], str(self.invited.public_id))

    def test_non_owner_cannot_list_group_invitations(self):
        self.client.force_authenticate(self.other)
        response = self.client.get(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/invitations/"
        )
        self.assertEqual(response.status_code, 403)


class CommunityGroupJoinPolicyTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="policy-owner", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="policy-member", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه با تأیید",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.group = CommunityGroup.objects.create(
            conversation=self.conversation, created_by=self.owner,
            join_policy=CommunityGroup.JoinPolicy.APPROVAL,
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)

    def test_open_policy_adds_member_immediately(self):
        self.group.join_policy = CommunityGroup.JoinPolicy.OPEN
        self.group.save(update_fields=["join_policy"])
        self.client.force_authenticate(self.member)
        response = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/join/",
            {}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["joined"])
        self.assertTrue(Participant.objects.filter(
            conversation=self.conversation, user=self.member, is_active=True
        ).exists())

    def test_approval_policy_does_not_add_member_before_owner_review(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/join/",
            {"message": "درخواست عضویت"}, format="json",
        )
        self.assertEqual(response.status_code, 202)
        self.assertFalse(response.data["joined"])
        self.assertTrue(CommunityGroupJoinRequest.objects.filter(
            group=self.group, user=self.member,
            status=CommunityGroupJoinRequest.Status.PENDING,
        ).exists())
        self.assertFalse(Participant.objects.filter(
            conversation=self.conversation, user=self.member, is_active=True
        ).exists())

    def test_open_group_does_not_create_approval_request(self):
        self.group.join_policy = CommunityGroup.JoinPolicy.OPEN
        self.group.save(update_fields=["join_policy"])
        self.client.force_authenticate(self.member)
        response = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/join-requests/",
            {"message": "درخواست عضویت"}, format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(CommunityGroupJoinRequest.objects.filter(
            group=self.group, user=self.member
        ).exists())

    def test_invite_only_policy_blocks_join_requests_too(self):
        self.group.join_policy = CommunityGroup.JoinPolicy.INVITE_ONLY
        self.group.save(update_fields=["join_policy"])
        self.client.force_authenticate(self.member)
        response = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/join-requests/",
            {"message": "درخواست عضویت"}, format="json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(CommunityGroupJoinRequest.objects.filter(
            group=self.group, user=self.member
        ).exists())

    def test_invite_only_policy_blocks_direct_join(self):
        self.group.join_policy = CommunityGroup.JoinPolicy.INVITE_ONLY
        self.group.save(update_fields=["join_policy"])
        self.client.force_authenticate(self.member)
        response = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/join/",
            {}, format="json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Participant.objects.filter(
            conversation=self.conversation, user=self.member
        ).exists())

    def test_new_user_created_groups_default_to_owner_approval(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post("/api/v1/messaging/community/groups/create/", {
            "title": "گروه تازه‌ساز",
            "group_type": "topic",
        }, format="json")
        self.assertEqual(response.status_code, 201)
        group = CommunityGroup.objects.get(conversation__public_id=response.data["public_id"])
        self.assertEqual(group.join_policy, CommunityGroup.JoinPolicy.APPROVAL)



class CommunityGroupVisibilityAndSyncTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="visibility-owner", password="Strong-pass-928!")
        self.member = User.objects.create_user(
            username="visibility-member", password="Strong-pass-928!",
            city="کرج", auto_join_city_groups=True,
        )
        self.open_conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه آزاد قابل مشاهده",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.open_group = CommunityGroup.objects.create(
            conversation=self.open_conversation, created_by=self.owner,
            city="کرج", join_policy=CommunityGroup.JoinPolicy.OPEN,
        )
        self.invite_conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه محرمانه دعوتی",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.invite_group = CommunityGroup.objects.create(
            conversation=self.invite_conversation, created_by=self.owner,
            city="کرج", join_policy=CommunityGroup.JoinPolicy.INVITE_ONLY,
        )
        self.approval_conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه نیازمند تأیید",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.approval_group = CommunityGroup.objects.create(
            conversation=self.approval_conversation, created_by=self.owner,
            city="کرج", join_policy=CommunityGroup.JoinPolicy.APPROVAL,
        )
        for conversation in [self.open_conversation, self.invite_conversation, self.approval_conversation]:
            Participant.objects.create(conversation=conversation, user=self.owner)

    def test_nonmember_cannot_discover_invite_only_group(self):
        self.client.force_authenticate(self.member)
        response = self.client.get("/api/v1/messaging/community/groups/")
        self.assertEqual(response.status_code, 200)
        visible_ids = {item["public_id"] for item in response.data}
        self.assertIn(str(self.open_conversation.public_id), visible_ids)
        self.assertIn(str(self.approval_conversation.public_id), visible_ids)
        self.assertNotIn(str(self.invite_conversation.public_id), visible_ids)
        open_item = next(item for item in response.data if item["public_id"] == str(self.open_conversation.public_id))
        self.assertFalse(open_item["is_member"])

    def test_invite_only_group_is_visible_to_its_members(self):
        Participant.objects.create(conversation=self.invite_conversation, user=self.member)
        self.client.force_authenticate(self.member)
        response = self.client.get("/api/v1/messaging/community/groups/")
        visible_ids = {item["public_id"] for item in response.data}
        self.assertIn(str(self.invite_conversation.public_id), visible_ids)
        private_item = next(item for item in response.data if item["public_id"] == str(self.invite_conversation.public_id))
        self.assertTrue(private_item["is_member"])

    def test_city_auto_sync_only_joins_open_groups(self):
        self.client.force_authenticate(self.member)
        response = self.client.post("/api/v1/messaging/community/city/sync/", {}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(Participant.objects.filter(
            conversation=self.open_conversation, user=self.member, is_active=True
        ).exists())
        self.assertFalse(Participant.objects.filter(
            conversation=self.invite_conversation, user=self.member, is_active=True
        ).exists())
        self.assertFalse(Participant.objects.filter(
            conversation=self.approval_conversation, user=self.member, is_active=True
        ).exists())

    def test_personalized_suggestions_hide_invite_only_groups_from_nonmembers(self):
        self.member.allow_personalized_recommendations = True
        self.member.save(update_fields=["allow_personalized_recommendations"])
        self.client.force_authenticate(self.member)
        response = self.client.get("/api/v1/messaging/community/suggestions/")
        self.assertEqual(response.status_code, 200)
        visible_ids = {item["public_id"] for item in response.data["groups"]}
        self.assertIn(str(self.open_conversation.public_id), visible_ids)
        self.assertIn(str(self.approval_conversation.public_id), visible_ids)
        self.assertNotIn(str(self.invite_conversation.public_id), visible_ids)


class CommunityGroupMemberLifecycleTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="lifecycle-owner", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="lifecycle-member", password="Strong-pass-928!")
        self.third = User.objects.create_user(username="lifecycle-third", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه چرخه اعضا",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.group = CommunityGroup.objects.create(
            conversation=self.conversation, created_by=self.owner,
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)
        Participant.objects.create(conversation=self.conversation, user=self.member)

    def test_owner_can_remove_member_but_not_self(self):
        self.client.force_authenticate(self.owner)
        removed = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/members/remove/",
            {"user_id": str(self.member.public_id)}, format="json",
        )
        self.assertEqual(removed.status_code, 200)
        self.assertFalse(Participant.objects.get(
            conversation=self.conversation, user=self.member
        ).is_active)

        self_remove = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/members/remove/",
            {"user_id": str(self.owner.public_id)}, format="json",
        )
        self.assertEqual(self_remove.status_code, 400)
        self.assertTrue(Participant.objects.get(
            conversation=self.conversation, user=self.owner
        ).is_active)

    def test_member_can_leave_but_owner_must_transfer_first(self):
        self.client.force_authenticate(self.owner)
        owner_leave = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/members/leave/",
            {}, format="json",
        )
        self.assertEqual(owner_leave.status_code, 400)
        self.client.force_authenticate(self.member)
        leave = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/members/leave/",
            {}, format="json",
        )
        self.assertEqual(leave.status_code, 200)
        self.assertFalse(Participant.objects.get(
            conversation=self.conversation, user=self.member
        ).is_active)

    def test_owner_can_transfer_ownership_only_to_active_member(self):
        self.client.force_authenticate(self.owner)
        invalid = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/members/transfer-owner/",
            {"user_id": str(self.third.public_id)}, format="json",
        )
        self.assertEqual(invalid.status_code, 400)
        valid = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/members/transfer-owner/",
            {"user_id": str(self.member.public_id)}, format="json",
        )
        self.assertEqual(valid.status_code, 200)
        self.group.refresh_from_db()
        self.assertEqual(self.group.created_by, self.member)

        self.client.force_authenticate(self.member)
        leave = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/members/leave/",
            {}, format="json",
        )
        self.assertEqual(leave.status_code, 400)

    def test_non_owner_cannot_remove_or_transfer(self):
        self.client.force_authenticate(self.member)
        remove = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/members/remove/",
            {"user_id": str(self.owner.public_id)}, format="json",
        )
        transfer = self.client.post(
            f"/api/v1/messaging/community/groups/{self.conversation.public_id}/members/transfer-owner/",
            {"user_id": str(self.member.public_id)}, format="json",
        )
        self.assertEqual(remove.status_code, 403)
        self.assertEqual(transfer.status_code, 403)
        self.group.refresh_from_db()
        self.assertEqual(self.group.created_by, self.owner)

    def test_owner_can_cancel_pending_invitation(self):
        invitation = CommunityGroupInvitation.objects.create(
            group=self.group, invited_user=self.third, invited_by=self.owner,
        )
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/messaging/community/invitations/{invitation.public_id}/cancel/",
            {}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        invitation.refresh_from_db()
        self.assertEqual(invitation.status, CommunityGroupInvitation.Status.CANCELLED)

    def test_non_owner_cannot_cancel_invitation(self):
        invitation = CommunityGroupInvitation.objects.create(
            group=self.group, invited_user=self.third, invited_by=self.owner,
        )
        self.client.force_authenticate(self.member)
        response = self.client.post(
            f"/api/v1/messaging/community/invitations/{invitation.public_id}/cancel/",
            {}, format="json",
        )
        self.assertEqual(response.status_code, 404)
        invitation.refresh_from_db()
        self.assertEqual(invitation.status, CommunityGroupInvitation.Status.PENDING)


class ConversationParticipantVisibilityTests(APITestCase):
    def test_conversation_payload_contains_only_active_participants(self):
        owner = User.objects.create_user(username="visibility-owner", password="Strong-pass-928!")
        former_member = User.objects.create_user(username="visibility-former", password="Strong-pass-928!")
        conversation = Conversation.objects.create(
            created_by=owner,
            title="گفتگوی اعضای فعال",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        Participant.objects.create(conversation=conversation, user=owner, is_active=True)
        Participant.objects.create(conversation=conversation, user=former_member, is_active=False)
        self.client.force_authenticate(owner)

        response = self.client.get("/api/v1/messaging/conversations/")

        self.assertEqual(response.status_code, 200)
        payload = next(item for item in response.data["results"] if item["public_id"] == str(conversation.public_id))
        participant_ids = {item["user_id"] for item in payload["participants"]}
        self.assertEqual(participant_ids, {str(owner.public_id)})

    def test_conversation_list_reports_unread_messages_from_other_members(self):
        owner = User.objects.create_user(username="unread-owner", password="Strong-pass-928!")
        sender = User.objects.create_user(username="unread-sender", password="Strong-pass-928!")
        conversation = Conversation.objects.create(
            created_by=owner,
            title="گفتگوی پیام‌خوانده‌نشده",
            conversation_type=Conversation.ConversationType.PRIVATE,
        )
        Participant.objects.create(conversation=conversation, user=owner, is_active=True)
        Participant.objects.create(conversation=conversation, user=sender, is_active=True)
        Message.objects.create(conversation=conversation, sender=sender, body="پیام دریافتی")
        Message.objects.create(conversation=conversation, sender=owner, body="پیام ارسالی")
        self.client.force_authenticate(owner)

        response = self.client.get("/api/v1/messaging/conversations/")

        payload = next(item for item in response.data["results"] if item["public_id"] == str(conversation.public_id))
        self.assertEqual(payload["unread_count"], 1)


class TeamConversationMembershipPrivacyTests(APITestCase):
    def setUp(self):
        from apps.ideas.models import Idea
        from apps.teams.models import Team, TeamMembership
        self.owner = User.objects.create_user(username="team-chat-owner", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="team-chat-member", password="Strong-pass-928!")
        self.idea = Idea.objects.create(
            owner=self.owner, title="ایده گفتگوی تیم", summary="خلاصه", description="شرح"
        )
        self.team = Team.objects.create(idea=self.idea, owner=self.owner, title="تیم گفتگوی خصوصی")
        self.membership = TeamMembership.objects.create(team=self.team, user=self.member)
        self.client.force_authenticate(self.member)
        response = self.client.post(f"/api/v1/messaging/conversations/team/{self.team.public_id}/", {}, format="json")
        self.assertEqual(response.status_code, 201)
        self.conversation_id = response.data["public_id"]

    def test_removed_team_member_cannot_discover_or_read_old_team_conversation(self):
        self.membership.delete()
        listed = self.client.get("/api/v1/messaging/conversations/")
        self.assertEqual(listed.status_code, 200)
        visible_ids = {row["public_id"] for row in listed.data["results"]}
        self.assertNotIn(self.conversation_id, visible_ids)
        messages = self.client.get(
            f"/api/v1/messaging/conversations/{self.conversation_id}/messages/"
        )
        self.assertEqual(messages.status_code, 404)

    def test_removed_team_member_cannot_send_message_even_if_participant_row_is_stale(self):
        self.membership.delete()
        response = self.client.post(
            f"/api/v1/messaging/conversations/{self.conversation_id}/messages/",
            {"body": "پیام غیرمجاز"}, format="json",
        )
        self.assertEqual(response.status_code, 404)
        self.assertFalse(Message.objects.filter(conversation__public_id=self.conversation_id).exists())

    def test_owner_resynchronization_deactivates_removed_member_participant(self):
        self.membership.delete()
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            f"/api/v1/messaging/conversations/team/{self.team.public_id}/", {}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        participant = Participant.objects.get(conversation__public_id=self.conversation_id, user=self.member)
        self.assertFalse(participant.is_active)


class InactiveCommunityGroupVisibilityTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="inactive-group-owner", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="inactive-group-member", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.owner, title="گروه غیرفعال",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.group = CommunityGroup.objects.create(
            conversation=self.conversation, created_by=self.owner, is_active=False,
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)
        Participant.objects.create(conversation=self.conversation, user=self.member)
        Message.objects.create(conversation=self.conversation, sender=self.owner, body="پیام قبلی")

    def test_inactive_group_is_hidden_from_conversation_list(self):
        self.client.force_authenticate(self.member)
        response = self.client.get("/api/v1/messaging/conversations/")
        self.assertEqual(response.status_code, 200)
        visible_ids = {row["public_id"] for row in response.data["results"]}
        self.assertNotIn(str(self.conversation.public_id), visible_ids)

    def test_inactive_group_messages_cannot_be_read_or_sent(self):
        self.client.force_authenticate(self.member)
        messages = self.client.get(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/"
        )
        self.assertEqual(messages.status_code, 404)
        sent = self.client.post(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/messages/",
            {"body": "پیام جدید"}, format="json",
        )
        self.assertEqual(sent.status_code, 404)
        self.assertEqual(Message.objects.filter(conversation=self.conversation).count(), 1)

    def test_inactive_group_read_receipt_is_hidden(self):
        self.client.force_authenticate(self.member)
        response = self.client.post(
            f"/api/v1/messaging/conversations/{self.conversation.public_id}/read/", {}, format="json"
        )
        self.assertEqual(response.status_code, 404)


class MessagingUserSearchTests(APITestCase):
    def setUp(self):
        self.viewer = User.objects.create_user(username="search-viewer", password="Strong-pass-928!")
        self.match = User.objects.create_user(
            username="ali-dev", password="Strong-pass-928!",
            display_name="علی توسعه‌دهنده", email="private@example.com",
            phone_number="+989121234567",
        )
        self.inactive = User.objects.create_user(
            username="ali-inactive", password="Strong-pass-928!",
            display_name="علی غیرفعال", is_active=False,
        )

    def test_search_returns_minimal_active_user_data_without_contact_details(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.get("/api/v1/messaging/users/search/?q=علی")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        result = response.data[0]
        self.assertEqual(result["public_id"], str(self.match.public_id))
        self.assertEqual(result["display_name"], "علی توسعه‌دهنده")
        self.assertEqual(result["username"], "ali-dev")
        self.assertNotIn("email", result)
        self.assertNotIn("phone_number", result)
        self.assertNotEqual(result["public_id"], str(self.viewer.public_id))

    def test_search_requires_at_least_two_characters(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.get("/api/v1/messaging/users/search/?q=a")
        self.assertEqual(response.status_code, 400)

    def test_search_requires_authentication(self):
        response = self.client.get("/api/v1/messaging/users/search/?q=ali")
        self.assertEqual(response.status_code, 401)

    def test_malformed_participant_ids_return_validation_error_not_server_error(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.post(
            "/api/v1/messaging/conversations/",
            {"participant_ids": ["not-a-uuid"]},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Conversation.objects.filter(created_by=self.viewer).exists())

    def test_duplicate_participant_ids_are_rejected(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.post(
            "/api/v1/messaging/conversations/",
            {"participant_ids": [str(self.match.public_id), str(self.match.public_id)]},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Conversation.objects.filter(created_by=self.viewer).exists())

    def test_non_string_title_is_rejected(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.post(
            "/api/v1/messaging/conversations/",
            {"participant_ids": [str(self.match.public_id)], "title": ["invalid"]},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Conversation.objects.filter(created_by=self.viewer).exists())

    def test_inactive_accounts_cannot_be_added_to_new_conversations(self):
        self.client.force_authenticate(self.viewer)
        response = self.client.post(
            "/api/v1/messaging/conversations/",
            {"participant_ids": [str(self.inactive.public_id)]},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Conversation.objects.filter(
            participants__user=self.viewer
        ).exists())


class CommunityGroupMetadataTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(username="metadata-owner", password="Strong-pass-928!")
        self.member = User.objects.create_user(username="metadata-member", password="Strong-pass-928!")
        self.conversation = Conversation.objects.create(
            created_by=self.owner,
            title="گروه اطلاعات",
            conversation_type=Conversation.ConversationType.GROUP,
        )
        self.group = CommunityGroup.objects.create(
            conversation=self.conversation,
            created_by=self.owner,
            join_policy=CommunityGroup.JoinPolicy.APPROVAL,
            group_type=CommunityGroup.GroupType.PROFESSIONAL,
            description="گروه آزمایشی",
        )
        Participant.objects.create(conversation=self.conversation, user=self.owner)
        Participant.objects.create(conversation=self.conversation, user=self.member)

    def test_owner_receives_group_metadata_and_owner_permission(self):
        self.client.force_authenticate(self.owner)
        response = self.client.get("/api/v1/messaging/conversations/")
        row = next(item for item in response.data["results"] if item["public_id"] == str(self.conversation.public_id))
        self.assertEqual(row["group"]["owner_id"], str(self.owner.public_id))
        self.assertEqual(row["group"]["owner_name"], self.owner.username)
        self.assertTrue(row["group"]["is_owner"])
        self.assertEqual(row["group"]["join_policy"], CommunityGroup.JoinPolicy.APPROVAL)
        self.assertEqual(row["group"]["group_type"], CommunityGroup.GroupType.PROFESSIONAL)

    def test_member_receives_metadata_but_not_owner_permissions(self):
        self.client.force_authenticate(self.member)
        response = self.client.get("/api/v1/messaging/conversations/")
        row = next(item for item in response.data["results"] if item["public_id"] == str(self.conversation.public_id))
        self.assertEqual(row["group"]["owner_id"], str(self.owner.public_id))
        self.assertFalse(row["group"]["is_owner"])
