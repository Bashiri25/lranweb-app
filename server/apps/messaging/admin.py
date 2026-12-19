from django.contrib import admin
from .models import Conversation, Participant, Message, CommunityGroup, CommunityGroupInvite, MessageReport, MessageReaction, MessageAttachment, MessagePin
admin.site.register(Conversation)
admin.site.register(Participant)
admin.site.register(Message)
admin.site.register(MessageReaction)
admin.site.register(MessageAttachment)
admin.site.register(MessagePin)
admin.site.register(CommunityGroup)
admin.site.register(CommunityGroupInvite)

admin.site.register(MessageReport)
