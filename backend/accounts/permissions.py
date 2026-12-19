"""Who may call what. Every view lists its roles, matching the Who column in the API contract."""

from rest_framework.permissions import IsAuthenticated

from accounts.models import Role


def only(*roles):
    """Allow these roles: `permission_classes = [only(Role.OFFICE)]`.

    On a path with a `learner_id`, a learner is also held to their own record.
    """

    class OnlyRoles(IsAuthenticated):
        def has_permission(self, request, view):
            user = request.user
            if not super().has_permission(request, view) or user.role not in roles:
                return False
            if user.role == Role.LEARNER and "learner_id" in view.kwargs:
                return view.kwargs["learner_id"] == user.person_id
            return True

    return OnlyRoles
