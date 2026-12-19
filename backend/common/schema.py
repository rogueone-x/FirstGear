from drf_spectacular.openapi import AutoSchema

from common.errors import ErrorSerializer


class ApiSchema(AutoSchema):
    """Documents the shared error shape on every operation, so the front end's types have it."""

    def _get_response_bodies(self, direction="response"):
        bodies = super()._get_response_bodies(direction)
        bodies["default"] = self._get_response_for_code(
            ErrorSerializer, "default", direction=direction
        )
        return bodies
