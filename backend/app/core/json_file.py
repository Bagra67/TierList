import json
from typing import Any

from fastapi.responses import JSONResponse

from app.constants.api import JSON_FILE_INDENT


class IndentedJSONResponse(JSONResponse):
    def render(self, content: Any) -> bytes:
        return json.dumps(content, ensure_ascii=False, indent=JSON_FILE_INDENT).encode("utf-8")
