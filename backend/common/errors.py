"""One error shape for the whole API: see "Conventions" in docs/api-contract.md."""

from django.core.exceptions import PermissionDenied
from django.http import Http404, JsonResponse
from rest_framework import exceptions, serializers
from rest_framework.response import Response
from rest_framework.views import set_rollback


class ErrorSerializer(serializers.Serializer):
    code = serializers.CharField()
    message = serializers.CharField(help_text="Safe to show to the user.")
    options = serializers.ListField(child=serializers.DictField())
    field = serializers.CharField(required=False, help_text="With INVALID: the field at fault.")


class ApiError(Exception):
    """Raise from a service or view to refuse a request."""

    def __init__(self, status, code, message, *, options=(), field=None):
        super().__init__(message)
        self.status = status
        self.body = {"code": code, "message": message, "options": list(options)}
        if field:
            self.body["field"] = field


def not_logged_in(message="Log in to continue."):
    return ApiError(401, "NOT_LOGGED_IN", message)


def not_allowed():
    return ApiError(403, "NOT_ALLOWED", "You don't have access to this.")


def not_found():
    return ApiError(404, "NOT_FOUND", "We couldn't find that.")


def invalid(message, field=None):
    return ApiError(422, "INVALID", message, field=field)


def unreadable():
    return invalid("We couldn't read that request.")


def _first_problem(detail, path=()):
    """The first message in a validation error, and the dotted path of its field."""
    if isinstance(detail, dict):
        key, value = next(iter(detail.items()))
        return _first_problem(value, path if key == "non_field_errors" else (*path, str(key)))
    if isinstance(detail, list):
        # A list of rows has an empty entry for each row that is fine.
        index, value = next((i, v) for i, v in enumerate(detail) if v)
        return _first_problem(value, (*path, str(index)) if isinstance(value, dict) else path)
    return str(detail), ".".join(path) or None


def _as_api_error(exc):
    match exc:
        case ApiError():
            return exc
        case exceptions.NotAuthenticated() | exceptions.AuthenticationFailed():
            return not_logged_in()
        case exceptions.PermissionDenied() | PermissionDenied():
            return not_allowed()
        case exceptions.NotFound() | Http404() | exceptions.MethodNotAllowed():
            return not_found()
        case exceptions.ValidationError():
            return invalid(*_first_problem(exc.detail))
        case exceptions.ParseError() | exceptions.UnsupportedMediaType():
            return unreadable()
        case exceptions.APIException() if exc.status_code < 500:
            return unreadable()


def exception_handler(exc, context):
    error = _as_api_error(exc)
    if error is None:
        return None  # A bug. Django logs it and calls server_error below.
    set_rollback()
    return Response(error.body, status=error.status)


# Django calls these three for failures outside REST Framework's views.


def _json(error):
    return JsonResponse(error.body, status=error.status)


def bad_request(request, exception):
    return _json(unreadable())


def page_not_found(request, exception):
    return _json(not_found())


def server_error(request):
    return _json(ApiError(500, "SERVER_ERROR", "Something went wrong on our side. Try again."))
