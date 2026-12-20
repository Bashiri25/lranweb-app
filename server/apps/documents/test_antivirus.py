from unittest.mock import MagicMock, patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, override_settings

from .antivirus import AntivirusUnavailable, MalwareDetected, scan_uploaded_file


@override_settings(
    ANTIVIRUS_SCAN_ENABLED=True,
    CLAMAV_HOST="clamav",
    CLAMAV_PORT=3310,
    CLAMAV_TIMEOUT=2,
)
class ClamAVStreamingProtocolTests(SimpleTestCase):
    def _client(self, response):
        client = MagicMock()
        client.__enter__.return_value = client
        client.recv.side_effect = [response]
        return client

    def test_clean_file_is_streamed_and_accepted(self):
        client = self._client(b"stream: OK\0")
        uploaded = SimpleUploadedFile("clean.txt", b"safe-content")
        with patch("apps.documents.antivirus.socket.create_connection", return_value=client):
            scan_uploaded_file(uploaded)

        calls = [call.args[0] for call in client.sendall.call_args_list]
        self.assertEqual(calls[0], b"zINSTREAM\0")
        self.assertIn(b"safe-content", calls)
        self.assertEqual(calls[-1], b"\0\0\0\0")
        self.assertEqual(uploaded.tell(), 0)

    def test_infected_file_is_rejected(self):
        client = self._client(b"stream: Eicar-Test-Signature FOUND\0")
        uploaded = SimpleUploadedFile("infected.txt", b"test-signature")
        with patch("apps.documents.antivirus.socket.create_connection", return_value=client):
            with self.assertRaises(MalwareDetected):
                scan_uploaded_file(uploaded)

    def test_scanner_connection_failure_is_fail_closed(self):
        uploaded = SimpleUploadedFile("unknown.txt", b"unknown")
        with patch(
            "apps.documents.antivirus.socket.create_connection",
            side_effect=OSError("connection refused"),
        ):
            with self.assertRaises(AntivirusUnavailable):
                scan_uploaded_file(uploaded)
        self.assertEqual(uploaded.tell(), 0)
