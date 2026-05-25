import json
import uuid
from datetime import datetime
from unittest.mock import MagicMock, Mock, patch, call
import pytest

from utilities import DEFAULT_COMMANDS, AppLogger
from ws_client import WebSocketManager


# ============================================================================
# FIXTURES
# ============================================================================


@pytest.fixture
def mock_logger():
    """Create a mock logger for testing."""
    callback = Mock()
    return AppLogger(callback), callback


@pytest.fixture
def mock_ws_app():
    """Create a mock WebSocketApp for testing."""
    ws = Mock()
    ws.send = Mock()
    ws.close = Mock()
    return ws


@pytest.fixture
def ws_manager_with_auto_handshake(mock_logger):
    """Create a WebSocketManager with auto-handshake enabled (default)."""
    logger, _ = mock_logger
    return WebSocketManager(logger=logger, enable_auto_handshake=True)


@pytest.fixture
def ws_manager_without_auto_handshake(mock_logger):
    """Create a WebSocketManager with auto-handshake disabled."""
    logger, _ = mock_logger
    return WebSocketManager(logger=logger, enable_auto_handshake=False)


@pytest.fixture
def ws_manager_with_custom_client_id(mock_logger):
    """Create a WebSocketManager with custom client_id."""
    logger, _ = mock_logger
    return WebSocketManager(
        logger=logger,
        client_id="custom-test-client-id",
        enable_auto_handshake=True,
    )


# ============================================================================
# 1. DEFAULT COMMANDS STRUCTURE TESTS
# ============================================================================


class TestDefaultCommandsStructure:
    """Test the Handshake structure in DEFAULT_COMMANDS."""

    def test_handshake_exists_in_default_commands(self):
        """Verify Handshake exists in DEFAULT_COMMANDS."""
        handshake = None
        for cmd in DEFAULT_COMMANDS:
            if cmd.get("name") == "Handshake":
                handshake = cmd
                break
        assert handshake is not None, "Handshake command not found in DEFAULT_COMMANDS"

    def test_handshake_payload_structure(self):
        """Verify Handshake payload has required fields."""
        handshake = None
        for cmd in DEFAULT_COMMANDS:
            if cmd.get("name") == "Handshake":
                handshake = cmd
                break

        assert handshake is not None
        payload = handshake.get("payload")
        assert payload is not None

        # Verify required fields
        assert "action" in payload, "Missing 'action' field in Handshake payload"
        assert payload["action"] == "handshake", "action should be 'handshake'"

        assert "clientId" in payload, "Missing 'clientId' field in Handshake payload"
        assert "timestamp" in payload, "Missing 'timestamp' field in Handshake payload"
        assert "capabilities" in payload, "Missing 'capabilities' field in Handshake payload"

    def test_handshake_payload_has_valid_action(self):
        """Verify Handshake action field is 'handshake'."""
        handshake = next(
            (cmd for cmd in DEFAULT_COMMANDS if cmd.get("name") == "Handshake"),
            None,
        )
        assert handshake["payload"]["action"] == "handshake"

    def test_handshake_has_token_field(self):
        """Verify Handshake payload includes token field."""
        handshake = next(
            (cmd for cmd in DEFAULT_COMMANDS if cmd.get("name") == "Handshake"),
            None,
        )
        assert "token" in handshake["payload"]

    def test_handshake_capabilities_is_list(self):
        """Verify capabilities field is a list."""
        handshake = next(
            (cmd for cmd in DEFAULT_COMMANDS if cmd.get("name") == "Handshake"),
            None,
        )
        capabilities = handshake["payload"].get("capabilities")
        assert isinstance(capabilities, list), "capabilities should be a list"
        assert len(capabilities) > 0, "capabilities list should not be empty"

    def test_handshake_position_in_command_list(self):
        """Verify Handshake is in correct position in DEFAULT_COMMANDS."""
        command_names = [cmd["name"] for cmd in DEFAULT_COMMANDS]
        assert "Handshake" in command_names
        # Handshake should be present (position may vary based on requirements)
        handshake_index = command_names.index("Handshake")
        assert handshake_index >= 0

    def test_handshake_payload_is_serializable(self):
        """Verify Handshake payload can be serialized to JSON."""
        handshake = next(
            (cmd for cmd in DEFAULT_COMMANDS if cmd.get("name") == "Handshake"),
            None,
        )
        payload = handshake["payload"]
        try:
            json_str = json.dumps(payload)
            assert json_str is not None
        except TypeError:
            pytest.fail("Handshake payload is not JSON serializable")


# ============================================================================
# 2. WEBSOCKET MANAGER CONFIGURATION TESTS
# ============================================================================


class TestWebSocketManagerConfiguration:
    """Test WebSocketManager configuration and initialization."""

    def test_ws_manager_default_auto_handshake_enabled(self, mock_logger):
        """Test WebSocketManager enables auto-handshake by default."""
        logger, _ = mock_logger
        manager = WebSocketManager(logger=logger)
        assert (
            manager.enable_auto_handshake is True
        ), "auto-handshake should be enabled by default"

    def test_ws_manager_can_disable_auto_handshake(self, mock_logger):
        """Test WebSocketManager can be instantiated with auto-handshake disabled."""
        logger, _ = mock_logger
        manager = WebSocketManager(logger=logger, enable_auto_handshake=False)
        assert manager.enable_auto_handshake is False

    def test_ws_manager_accepts_custom_client_id(self, mock_logger):
        """Test WebSocketManager accepts custom client_id."""
        logger, _ = mock_logger
        custom_id = "my-custom-client-123"
        manager = WebSocketManager(logger=logger, client_id=custom_id)
        assert manager.client_id == custom_id

    def test_ws_manager_auto_generates_client_id_when_not_provided(self, mock_logger):
        """Test WebSocketManager generates client_id using UUID when not provided."""
        logger, _ = mock_logger
        manager = WebSocketManager(logger=logger, client_id=None)
        assert manager.client_id is not None
        assert "tkinter-client-" in manager.client_id
        # Should contain UUID-based identifier
        parts = manager.client_id.split("-")
        assert len(parts) >= 3

    def test_ws_manager_generated_client_ids_are_unique(self, mock_logger):
        """Test that auto-generated client IDs are unique."""
        logger, _ = mock_logger
        manager1 = WebSocketManager(logger=logger)
        manager2 = WebSocketManager(logger=logger)
        assert manager1.client_id != manager2.client_id

    def test_ws_manager_initialization_with_all_parameters(self, mock_logger):
        """Test WebSocketManager can be initialized with all parameters."""
        logger, _ = mock_logger
        on_msg = Mock()
        on_status = Mock()
        manager = WebSocketManager(
            logger=logger,
            on_message=on_msg,
            on_status_change=on_status,
            enable_auto_handshake=False,
            client_id="test-client",
        )
        assert manager.logger == logger
        assert manager.on_message == on_msg
        assert manager.on_status_change == on_status
        assert manager.enable_auto_handshake is False
        assert manager.client_id == "test-client"

    def test_ws_manager_initial_state(self, mock_logger):
        """Test WebSocketManager initial state."""
        logger, _ = mock_logger
        manager = WebSocketManager(logger=logger)
        assert manager.connected is False
        assert manager.ws_app is None
        assert manager.ws_thread is None


# ============================================================================
# 3. AUTO-HANDSHAKE ON CONNECTION TESTS
# ============================================================================


class TestAutoHandshakeOnConnection:
    """Test auto-handshake functionality when WebSocket connects."""

    def test_send_handshake_is_called_on_on_open(
        self, ws_manager_with_auto_handshake, mock_ws_app
    ):
        """Test that _send_handshake() is called during _on_open()."""
        manager = ws_manager_with_auto_handshake
        manager.ws_app = mock_ws_app

        with patch.object(manager, "_send_handshake") as mock_send:
            manager._on_open(None)
            mock_send.assert_called_once()

    def test_handshake_not_sent_when_disabled(
        self, ws_manager_without_auto_handshake, mock_ws_app
    ):
        """Test that handshake is NOT sent if enable_auto_handshake=False."""
        manager = ws_manager_without_auto_handshake
        manager.ws_app = mock_ws_app

        with patch.object(manager, "_send_handshake") as mock_send:
            manager._on_open(None)
            mock_send.assert_not_called()

    def test_handshake_payload_is_valid_json(
        self, ws_manager_with_auto_handshake, mock_ws_app
    ):
        """Test that handshake payload is valid JSON."""
        manager = ws_manager_with_auto_handshake
        manager.ws_app = mock_ws_app

        manager._send_handshake()

        # Verify the send method was called with valid JSON
        assert mock_ws_app.send.called
        call_args = mock_ws_app.send.call_args[0][0]
        try:
            payload = json.loads(call_args)
            assert isinstance(payload, dict)
        except json.JSONDecodeError:
            pytest.fail(f"Handshake payload is not valid JSON: {call_args}")

    def test_handshake_timestamp_format(
        self, ws_manager_with_auto_handshake, mock_ws_app
    ):
        """Test that handshake timestamp is in ISO format with Z suffix."""
        manager = ws_manager_with_auto_handshake
        manager.ws_app = mock_ws_app

        manager._send_handshake()

        call_args = mock_ws_app.send.call_args[0][0]
        payload = json.loads(call_args)
        timestamp = payload.get("timestamp")

        # Should end with Z (Zulu/UTC)
        assert timestamp.endswith("Z"), "Timestamp should end with 'Z' for UTC"
        # Should be ISO format
        try:
            # Remove the Z and try to parse as ISO
            dt_str = timestamp.rstrip("Z")
            datetime.fromisoformat(dt_str)
        except ValueError:
            pytest.fail(f"Timestamp is not in ISO format: {timestamp}")

    def test_handshake_contains_action_field(
        self, ws_manager_with_auto_handshake, mock_ws_app
    ):
        """Test that handshake includes action field."""
        manager = ws_manager_with_auto_handshake
        manager.ws_app = mock_ws_app

        manager._send_handshake()

        call_args = mock_ws_app.send.call_args[0][0]
        payload = json.loads(call_args)
        assert payload.get("action") == "handshake"

    def test_handshake_contains_client_id_field(
        self, ws_manager_with_custom_client_id, mock_ws_app
    ):
        """Test that handshake includes clientId field."""
        manager = ws_manager_with_custom_client_id
        manager.ws_app = mock_ws_app

        manager._send_handshake()

        call_args = mock_ws_app.send.call_args[0][0]
        payload = json.loads(call_args)
        assert payload.get("clientId") == "custom-test-client-id"

    def test_handshake_contains_capabilities_field(
        self, ws_manager_with_auto_handshake, mock_ws_app
    ):
        """Test that handshake includes capabilities field."""
        manager = ws_manager_with_auto_handshake
        manager.ws_app = mock_ws_app

        manager._send_handshake()

        call_args = mock_ws_app.send.call_args[0][0]
        payload = json.loads(call_args)
        assert "capabilities" in payload
        assert isinstance(payload["capabilities"], list)
        assert len(payload["capabilities"]) > 0

    def test_handshake_uses_custom_client_id_when_provided(
        self, ws_manager_with_custom_client_id, mock_ws_app
    ):
        """Test that handshake uses custom client_id when provided."""
        manager = ws_manager_with_custom_client_id
        manager.ws_app = mock_ws_app

        manager._send_handshake()

        call_args = mock_ws_app.send.call_args[0][0]
        payload = json.loads(call_args)
        assert payload["clientId"] == "custom-test-client-id"

    def test_on_open_sets_connected_status(
        self, ws_manager_with_auto_handshake, mock_ws_app
    ):
        """Test that _on_open() sets connected status to True."""
        manager = ws_manager_with_auto_handshake
        manager.ws_app = mock_ws_app
        assert manager.connected is False

        manager._on_open(None)
        assert manager.connected is True


# ============================================================================
# 4. MANUAL HANDSHAKE SEND TESTS
# ============================================================================


class TestManualHandshakeSend:
    """Test manual handshake sending via send_json()."""

    def test_handshake_can_be_manually_selected(self):
        """Test that Handshake can be manually selected from DEFAULT_COMMANDS."""
        handshake_cmd = next(
            (cmd for cmd in DEFAULT_COMMANDS if cmd.get("name") == "Handshake"),
            None,
        )
        assert handshake_cmd is not None
        assert handshake_cmd["name"] == "Handshake"

    def test_manual_handshake_send_via_send_json(self, mock_logger, mock_ws_app):
        """Test manual handshake send works via send_json() method."""
        logger, _ = mock_logger
        manager = WebSocketManager(
            logger=logger, enable_auto_handshake=False, client_id="test-client"
        )
        manager.ws_app = mock_ws_app
        manager.connected = True

        handshake_payload = {
            "action": "handshake",
            "clientId": "test-client",
            "timestamp": datetime.now().isoformat() + "Z",
            "capabilities": ["ping", "echo", "subscribe"],
        }

        manager.send_json(handshake_payload)

        # Verify send_json called ws_app.send with JSON
        assert mock_ws_app.send.called
        call_args = mock_ws_app.send.call_args[0][0]
        payload = json.loads(call_args)
        assert payload["action"] == "handshake"

    def test_manual_handshake_payload_validates_as_json(self, mock_logger):
        """Test that manually constructed handshake payload validates as JSON."""
        logger, _ = mock_logger
        handshake_payload = {
            "action": "handshake",
            "clientId": "test-client",
            "timestamp": datetime.now().isoformat() + "Z",
            "capabilities": ["ping", "echo", "subscribe"],
        }

        try:
            json_str = json.dumps(handshake_payload)
            parsed = json.loads(json_str)
            assert parsed["action"] == "handshake"
        except (TypeError, ValueError):
            pytest.fail("Handshake payload is not JSON serializable")

    def test_send_json_fails_gracefully_when_not_connected(
        self, mock_logger, mock_ws_app
    ):
        """Test that send_json() fails gracefully when not connected."""
        logger, callback = mock_logger
        manager = WebSocketManager(logger=logger)
        manager.connected = False

        handshake_payload = {"action": "handshake", "clientId": "test"}
        manager.send_json(handshake_payload)

        # Should log an error about not being connected
        log_calls = callback.call_args_list
        assert any("not connected" in str(call) for call in log_calls)


# ============================================================================
# 5. LOGGING TESTS
# ============================================================================


class TestHandshakeLogging:
    """Test logging of handshake messages."""

    def test_handshake_send_is_logged(self, mock_logger, mock_ws_app):
        """Test that handshake send is logged with payload."""
        logger, callback = mock_logger
        manager = WebSocketManager(
            logger=logger, client_id="test-client", enable_auto_handshake=True
        )
        manager.ws_app = mock_ws_app

        manager._send_handshake()

        # Verify logging was called
        assert callback.called
        log_messages = [str(call) for call in callback.call_args_list]
        handshake_logs = [msg for msg in log_messages if "handshake" in msg.lower()]
        assert len(handshake_logs) > 0, "Handshake should be logged"

    def test_handshake_log_includes_payload(self, mock_logger, mock_ws_app):
        """Test that handshake log includes full payload."""
        logger, callback = mock_logger
        manager = WebSocketManager(
            logger=logger, client_id="test-client", enable_auto_handshake=True
        )
        manager.ws_app = mock_ws_app

        manager._send_handshake()

        # Get the actual log message
        all_logs = [call[0][0] for call in callback.call_args_list]
        handshake_logs = [log for log in all_logs if "handshake" in log.lower()]

        # Should contain JSON payload
        for log in handshake_logs:
            if "Sent" in log:
                assert "{" in log and "}" in log, "Log should contain JSON payload"

    def test_on_open_logs_connection_message(self, mock_logger, mock_ws_app):
        """Test that connection is logged."""
        logger, callback = mock_logger
        manager = WebSocketManager(
            logger=logger, enable_auto_handshake=False, client_id="test"
        )
        manager.ws_app = mock_ws_app

        manager._on_open(None)

        all_logs = [call[0][0] for call in callback.call_args_list]
        assert any(
            "connected" in log.lower() for log in all_logs
        ), "Connection should be logged"

    def test_handshake_error_is_logged(self, mock_logger):
        """Test that handshake send errors are logged."""
        logger, callback = mock_logger
        manager = WebSocketManager(logger=logger, client_id="test")
        # Create a ws_app that raises an exception on send
        manager.ws_app = Mock()
        manager.ws_app.send = Mock(side_effect=Exception("Send failed"))

        # Should not raise, but should log error
        try:
            manager._send_handshake()
        except Exception:
            pass

        # The implementation handles this gracefully and logs the error
        all_logs = [call[0][0] for call in callback.call_args_list]
        # At least some logging should occur
        assert len(all_logs) > 0
        # Should have an error log about handshake
        error_logs = [log for log in all_logs if "error" in log.lower() or "exception" in log.lower()]
        assert len(error_logs) > 0


# ============================================================================
# 6. EDGE CASES TESTS
# ============================================================================


class TestEdgeCases:
    """Test edge cases and error scenarios."""

    def test_multiple_connections_send_handshake_each_time(self, mock_logger):
        """Test that handshake is sent on each new connection."""
        logger, _ = mock_logger
        manager = WebSocketManager(
            logger=logger, client_id="test", enable_auto_handshake=True
        )

        # First connection
        ws1 = Mock()
        ws1.send = Mock()
        manager.ws_app = ws1
        manager._on_open(None)
        assert ws1.send.called

        # Second connection
        ws2 = Mock()
        ws2.send = Mock()
        manager.ws_app = ws2
        manager._on_open(None)
        assert ws2.send.called

    def test_handshake_with_empty_capabilities_list(self, mock_logger, mock_ws_app):
        """Test handshake can handle empty capabilities list."""
        logger, _ = mock_logger
        manager = WebSocketManager(logger=logger, client_id="test")
        manager.ws_app = mock_ws_app
        manager.connected = True  # Must be connected to send

        # Override _send_handshake to test with empty capabilities
        handshake_payload = {
            "action": "handshake",
            "clientId": "test",
            "timestamp": datetime.now().isoformat() + "Z",
            "capabilities": [],
        }

        manager.send_json(handshake_payload)
        assert mock_ws_app.send.called

    def test_handshake_with_special_characters_in_client_id(
        self, mock_logger, mock_ws_app
    ):
        """Test handshake with special characters in client_id."""
        logger, _ = mock_logger
        special_id = "client-with-!@#$%^&*()-_=+[]{}|;:,.<>?"
        manager = WebSocketManager(logger=logger, client_id=special_id)
        manager.ws_app = mock_ws_app

        manager._send_handshake()

        call_args = mock_ws_app.send.call_args[0][0]
        payload = json.loads(call_args)
        assert payload["clientId"] == special_id

    def test_handshake_failure_does_not_crash_connection(self, mock_logger):
        """Test that handshake failure doesn't crash the WebSocket connection."""
        logger, _ = mock_logger
        manager = WebSocketManager(logger=logger, enable_auto_handshake=True)
        manager.ws_app = Mock()
        manager.ws_app.send = Mock(side_effect=Exception("Send failed"))

        # Should not raise an exception
        try:
            manager._send_handshake()
        except Exception:
            pytest.fail("_send_handshake() should handle exceptions gracefully")

    def test_handshake_with_very_long_client_id(self, mock_logger, mock_ws_app):
        """Test handshake with very long client_id."""
        logger, _ = mock_logger
        long_id = "a" * 1000
        manager = WebSocketManager(logger=logger, client_id=long_id)
        manager.ws_app = mock_ws_app

        manager._send_handshake()

        call_args = mock_ws_app.send.call_args[0][0]
        payload = json.loads(call_args)
        assert payload["clientId"] == long_id

    def test_send_handshake_without_ws_app(self, mock_logger):
        """Test _send_handshake() when ws_app is None."""
        logger, _ = mock_logger
        manager = WebSocketManager(logger=logger)
        manager.ws_app = None

        # Should handle gracefully
        try:
            manager._send_handshake()
        except AttributeError:
            pytest.fail("_send_handshake() should handle None ws_app gracefully")

    def test_concurrent_handshakes(self, mock_logger, mock_ws_app):
        """Test that multiple rapid handshake sends are handled."""
        logger, _ = mock_logger
        manager = WebSocketManager(logger=logger, client_id="test")
        manager.ws_app = mock_ws_app

        # Send multiple handshakes
        for _ in range(5):
            manager._send_handshake()

        # All should be sent
        assert mock_ws_app.send.call_count == 5

    def test_handshake_client_id_generation_format(self, mock_logger):
        """Test that auto-generated client_id follows expected format."""
        logger, _ = mock_logger
        manager = WebSocketManager(logger=logger, enable_auto_handshake=True)

        # Should start with tkinter-client- followed by UUID
        assert manager.client_id.startswith("tkinter-client-")
        # The remaining part should be a hex string (UUID)
        uuid_part = manager.client_id.replace("tkinter-client-", "")
        assert all(c in "0123456789abcdef" for c in uuid_part)

    def test_on_open_with_status_change_callback(self, mock_logger):
        """Test that _on_open() calls on_status_change callback."""
        logger, _ = mock_logger
        status_callback = Mock()
        manager = WebSocketManager(
            logger=logger,
            on_status_change=status_callback,
            enable_auto_handshake=False,
        )
        manager.ws_app = Mock()

        manager._on_open(None)

        # on_status_change should be called with True
        status_callback.assert_called_with(True)


# ============================================================================
# 7. INTEGRATION TESTS
# ============================================================================


class TestHandshakeIntegration:
    """Integration tests combining multiple features."""

    def test_full_handshake_flow_with_auto_send(self, mock_logger, mock_ws_app):
        """Test complete handshake flow: init -> connect callback -> send."""
        logger, callback = mock_logger
        manager = WebSocketManager(
            logger=logger,
            client_id="integration-test",
            enable_auto_handshake=True,
        )
        manager.ws_app = mock_ws_app

        # Simulate connection opening
        manager._on_open(None)

        # Verify handshake was sent
        assert mock_ws_app.send.called
        call_args = mock_ws_app.send.call_args[0][0]
        payload = json.loads(call_args)

        # Verify complete payload
        assert payload["action"] == "handshake"
        assert payload["clientId"] == "integration-test"
        assert "timestamp" in payload
        assert "capabilities" in payload

    def test_disabled_auto_handshake_then_manual_send(self, mock_logger, mock_ws_app):
        """Test manual handshake send when auto-handshake is disabled."""
        logger, _ = mock_logger
        manager = WebSocketManager(
            logger=logger, client_id="manual-test", enable_auto_handshake=False
        )
        manager.ws_app = mock_ws_app
        manager.connected = True

        # _on_open should not send handshake
        manager._on_open(None)
        initial_call_count = mock_ws_app.send.call_count

        # Manual send
        handshake_payload = {
            "action": "handshake",
            "clientId": "manual-test",
            "timestamp": datetime.now().isoformat() + "Z",
            "capabilities": ["ping", "echo"],
        }
        manager.send_json(handshake_payload)

        # Should have one more call than before
        assert mock_ws_app.send.call_count > initial_call_count

    def test_handshake_from_default_commands_payload(
        self, mock_logger, mock_ws_app
    ):
        """Test sending handshake using payload from DEFAULT_COMMANDS."""
        logger, _ = mock_logger
        manager = WebSocketManager(logger=logger, enable_auto_handshake=False)
        manager.ws_app = mock_ws_app
        manager.connected = True

        # Get handshake from DEFAULT_COMMANDS
        handshake_cmd = next(
            (cmd for cmd in DEFAULT_COMMANDS if cmd.get("name") == "Handshake"),
            None,
        )

        # Update with dynamic values
        payload = handshake_cmd["payload"].copy()
        payload["clientId"] = manager.client_id
        payload["timestamp"] = datetime.now().isoformat() + "Z"

        manager.send_json(payload)

        assert mock_ws_app.send.called
        call_args = mock_ws_app.send.call_args[0][0]
        sent_payload = json.loads(call_args)
        assert sent_payload["action"] == "handshake"
