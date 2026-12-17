import unittest
from unittest.mock import MagicMock, patch

from scripts import course


class WaitForTest(unittest.TestCase):
    @patch("scripts.course.time.sleep")
    @patch("scripts.course.urlopen")
    def test_retries_after_connection_reset(self, urlopen, sleep):
        response = MagicMock()
        response.__enter__.return_value.status = 200
        urlopen.side_effect = [ConnectionResetError("service starting"), response]

        course.wait_for("http://service.test/health", timeout_seconds=1)

        self.assertEqual(urlopen.call_count, 2)
        sleep.assert_called_once_with(1)


if __name__ == "__main__":
    unittest.main()
