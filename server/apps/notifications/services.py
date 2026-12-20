from apps.notifications.models import Notification


def create_user_notification(
    *,
    recipient,
    actor=None,
    notification_type=Notification.Type.SYSTEM,
    title,
    body="",
    target_type="",
    target_id="",
):
    """Create a notification for one explicit recipient.

    Callers must establish that the recipient is entitled to know about the
    underlying event. Notification visibility is never used as authorization
    for the target object itself.
    """
    if recipient is None:
        raise ValueError("اعلان باید گیرنده مشخص داشته باشد.")
    if actor is not None and actor.pk == recipient.pk:
        return None
    return Notification.objects.create(
        recipient=recipient,
        actor=actor,
        notification_type=notification_type,
        title=title[:180],
        body=body[:500],
        target_type=target_type[:60],
        target_id=str(target_id)[:80],
    )
