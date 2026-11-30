"""Secure credential storage using system keyring (Windows Credential Manager).

K.1: every use of the system keychain goes through :func:`_keyring`, which
refuses the real keychain while tests run (pytest loaded) or when HOME is
not the account's own home folder (the harness and the tests run with a
scratch HOME), unless a stand-in was handed over with :func:`use_keychain`
(``MemoryKeychain`` below). The refusal makes every lookup "not found" and
every store fail, so the settings file is used as before.
"""

import os
import sys
from typing import Dict, Optional, Tuple

import keyring


# Service name for the application in the credential store
SERVICE_NAME = "WriterPlatform"


class MemoryKeychain:
    """A keychain in memory, with keyring's three calls: for tests and the
    harness. Never touches the system's keychain."""

    priority = 1

    def __init__(self):
        self.items: Dict[Tuple[str, str], str] = {}

    def get_password(self, service: str, key: str) -> Optional[str]:
        return self.items.get((service, key))

    def set_password(self, service: str, key: str, value: str) -> None:
        self.items[(service, key)] = value

    def delete_password(self, service: str, key: str) -> None:
        if (service, key) not in self.items:
            raise keyring.errors.PasswordDeleteError("not found")
        del self.items[(service, key)]


_stand_in = None          # a MemoryKeychain (or alike) handed over by a test


def use_keychain(stand_in) -> None:
    """Use ``stand_in`` instead of the system keychain (None: the system's
    again, where allowed)."""
    global _stand_in
    _stand_in = stand_in


def real_keychain_refused() -> bool:
    """True when the real keychain must not be touched: under pytest, with
    a scratch HOME, or with WRITINGAID_NO_KEYCHAIN set."""
    if "pytest" in sys.modules or os.environ.get("PYTEST_CURRENT_TEST"):
        return True
    if os.environ.get("WRITINGAID_NO_KEYCHAIN"):
        return True
    try:
        import pwd
        from pathlib import Path
        if Path.home().resolve() != Path(pwd.getpwuid(os.getuid()).pw_dir).resolve():
            return True
    except Exception:
        pass                 # no pwd (Windows): HOME is not how tests are kept apart there
    return False


class _Refused:
    """What the keychain looks like when the real one is refused."""

    priority = 0

    def get_password(self, service, key):
        return None

    def set_password(self, service, key, value):
        raise RuntimeError("the system keychain is not used here")

    def delete_password(self, service, key):
        raise keyring.errors.PasswordDeleteError("not found")


def _keyring():
    """The stand-in, the refusal, or the keyring module."""
    if _stand_in is not None:
        return _stand_in
    if real_keychain_refused():
        return _Refused()
    return keyring


def keychain_available() -> bool:
    """Whether a keychain that can hold keys is here (a stand-in counts).
    Some Linux desktops have none: keyring's fail or null backend."""
    if _stand_in is not None:
        return True
    if real_keychain_refused():
        return False
    try:
        backend = keyring.get_keyring()
        return float(getattr(backend, "priority", 0) or 0) > 0
    except Exception:
        return False


class CredentialManager:
    """Manage secure storage of API keys and credentials.

    Uses the system keyring (Windows Credential Manager on Windows,
    Keychain on macOS, Secret Service on Linux).
    """

    # Credential keys
    HUGGINGFACE_TOKEN = "huggingface_token"
    CLAUDE_API_KEY = "claude_api_key"
    OPENAI_API_KEY = "openai_api_key"
    GEMINI_API_KEY = "gemini_api_key"
    # Modal cloud-training tokens. The SDK reads them from
    # MODAL_TOKEN_ID + MODAL_TOKEN_SECRET env vars (or ~/.modal.toml);
    # we mirror the env-var names as keystore keys so the cloud
    # module can look them up by the same name it'd inject into the
    # environment on submit.
    MODAL_TOKEN_ID = "modal_token_id"
    MODAL_TOKEN_SECRET = "modal_token_secret"

    def __init__(self, service_name: str = SERVICE_NAME):
        """Initialize credential manager.

        Args:
            service_name: Service name for credential storage
        """
        self.service_name = service_name

    def store_credential(self, key: str, value: str) -> bool:
        """Store a credential securely.

        Args:
            key: Credential identifier (e.g., 'huggingface_token')
            value: The credential value to store

        Returns:
            True if stored successfully, False otherwise
        """
        if not value:
            # Don't store empty values, delete instead
            return self.delete_credential(key)

        try:
            _keyring().set_password(self.service_name, key, value)
            return True
        except Exception as e:
            print(f"Failed to store credential '{key}': {e}")
            return False

    def get_credential(self, key: str) -> Optional[str]:
        """Retrieve a credential from secure storage.

        Args:
            key: Credential identifier

        Returns:
            Credential value or None if not found
        """
        try:
            return _keyring().get_password(self.service_name, key)
        except Exception as e:
            print(f"Failed to retrieve credential '{key}': {e}")
            return None

    def delete_credential(self, key: str) -> bool:
        """Delete a credential from secure storage.

        Args:
            key: Credential identifier

        Returns:
            True if deleted (or didn't exist), False on error
        """
        try:
            _keyring().delete_password(self.service_name, key)
            return True
        except keyring.errors.PasswordDeleteError:
            # Credential doesn't exist, that's fine
            return True
        except Exception as e:
            print(f"Failed to delete credential '{key}': {e}")
            return False

    def has_credential(self, key: str) -> bool:
        """Check if a credential exists.

        Args:
            key: Credential identifier

        Returns:
            True if credential exists, False otherwise
        """
        return self.get_credential(key) is not None

    # Convenience methods for specific credentials

    def store_huggingface_token(self, token: str) -> bool:
        """Store Hugging Face API token."""
        return self.store_credential(self.HUGGINGFACE_TOKEN, token)

    def get_huggingface_token(self) -> Optional[str]:
        """Get Hugging Face API token."""
        return self.get_credential(self.HUGGINGFACE_TOKEN)

    def store_api_key(self, provider: str, api_key: str) -> bool:
        """Store API key for a provider.

        Args:
            provider: Provider name (claude, openai, gemini)
            api_key: The API key

        Returns:
            True if stored successfully
        """
        key_map = {
            "claude": self.CLAUDE_API_KEY,
            "openai": self.OPENAI_API_KEY,
            "chatgpt": self.OPENAI_API_KEY,
            "gemini": self.GEMINI_API_KEY,
        }
        key = key_map.get(provider.lower())
        if key:
            return self.store_credential(key, api_key)
        return False

    def get_api_key(self, provider: str) -> Optional[str]:
        """Get API key for a provider.

        Args:
            provider: Provider name (claude, openai, gemini)

        Returns:
            API key or None
        """
        key_map = {
            "claude": self.CLAUDE_API_KEY,
            "openai": self.OPENAI_API_KEY,
            "chatgpt": self.OPENAI_API_KEY,
            "gemini": self.GEMINI_API_KEY,
        }
        key = key_map.get(provider.lower())
        if key:
            return self.get_credential(key)
        return None


# Global instance
_credential_manager: Optional[CredentialManager] = None


def get_credential_manager() -> CredentialManager:
    """Get global credential manager instance.

    Returns:
        CredentialManager instance
    """
    global _credential_manager
    if _credential_manager is None:
        _credential_manager = CredentialManager()
    return _credential_manager
