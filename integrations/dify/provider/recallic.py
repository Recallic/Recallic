from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from recallic_client import RecallicError, check_credentials


class RecallicProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        try:
            check_credentials(credentials)
        except RecallicError as e:
            raise ToolProviderCredentialValidationError(str(e)) from None
