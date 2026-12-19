from django.contrib import admin
from .models import (
    Conversation, Participant, Message, CommunityGroup,
    CommunityGroupInvitation, CommunityGroupJoinRequest,
)

admin.site.register(Conversation)
admin.site.register(Participant)
admin.site.register(Message)
admin.site.register(CommunityGroup)
admin.site.register(CommunityGroupInvitation)
admin.site.register(CommunityGroupJoinRequest)
