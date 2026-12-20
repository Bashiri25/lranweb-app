import socket
import struct

from django.conf import settings


class MalwareDetected(Exception):
    """Raised when ClamAV reports an uploaded file as infected."""


class AntivirusUnavailable(Exception):
    """Raised when the antivirus daemon cannot complete a scan."""


def scan_uploaded_file(uploaded_file):
    """Stream an upload to ClamAV using INSTREAM without buffering the whole file."""
    if not settings.ANTIVIRUS_SCAN_ENABLED:
        return

    uploaded_file.seek(0)
    try:
        with socket.create_connection(
            (settings.CLAMAV_HOST, settings.CLAMAV_PORT),
            timeout=settings.CLAMAV_TIMEOUT,
        ) as client:
            client.settimeout(settings.CLAMAV_TIMEOUT)
            client.sendall(b"zINSTREAM\0")
            for chunk in uploaded_file.chunks(chunk_size=1024 * 1024):
                client.sendall(struct.pack("!I", len(chunk)))
                client.sendall(chunk)
            client.sendall(struct.pack("!I", 0))

            response = bytearray()
            while not response.endswith(b"\0") and len(response) < 4096:
                part = client.recv(1024)
                if not part:
                    break
                response.extend(part)

        result = response.decode("utf-8", errors="replace").strip("\0\r\n")
        if result.endswith(" FOUND"):
            raise MalwareDetected("ClamAV detected malware in the uploaded file.")
        if not result.endswith(" OK"):
            raise AntivirusUnavailable("ClamAV returned an invalid or error response.")
    except MalwareDetected:
        raise
    except (OSError, socket.timeout, struct.error) as exc:
        raise AntivirusUnavailable("The antivirus scanner is unavailable.") from exc
    finally:
        uploaded_file.seek(0)
