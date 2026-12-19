import subprocess
from django.conf import settings


def scan_message_attachment(attachment):
    """Run ClamAV when configured; fail closed when scanner is missing or unavailable."""
    try:
        result = subprocess.run(
            [settings.CLAMSCAN_BINARY, "--no-summary", attachment.file.path],
            capture_output=True,
            text=True,
            timeout=settings.MESSAGE_ATTACHMENT_SCAN_TIMEOUT,
            check=False,
        )
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired):
        return attachment.ScanStatus.PENDING

    if result.returncode == 0:
        attachment.scan_status = attachment.ScanStatus.CLEAN
        attachment.save(update_fields=["scan_status"])
        return attachment.ScanStatus.CLEAN

    if result.returncode == 1:
        attachment.file.delete(save=False)
        attachment.scan_status = attachment.ScanStatus.REJECTED
        attachment.save(update_fields=["file", "scan_status"])
        return attachment.ScanStatus.REJECTED

    return attachment.ScanStatus.PENDING
