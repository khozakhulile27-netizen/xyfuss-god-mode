import unittest
from unittest.mock import Mock, patch

from core.command_center import CommandCenter


class TestCommandCenterAuthentication(unittest.TestCase):
    def test_denied_authentication_blocks_command(self):
        authentication = Mock()
        authentication.require_authentication.side_effect = PermissionError(
            "Authentication required"
        )
        action = Mock()
        center = CommandCenter(authentication=authentication)
        center.register(
            "work discover",
            action,
            requires_authentication=True,
        )

        with patch("builtins.print"):
            center.execute("work discover")

        authentication.require_authentication.assert_called_once_with()
        action.assert_not_called()

    def test_missing_authentication_service_blocks_command(self):
        action = Mock()
        center = CommandCenter(authentication=None)
        center.register(
            "work candidates",
            action,
            requires_authentication=True,
        )

        with patch("builtins.print"):
            center.execute("work candidates")

        action.assert_not_called()

    def test_successful_authentication_allows_command(self):
        authentication = Mock()
        action = Mock()
        center = CommandCenter(authentication=authentication)
        center.register(
            "work candidates",
            action,
            requires_authentication=True,
        )

        center.execute("work candidates")

        authentication.require_authentication.assert_called_once_with()
        action.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
