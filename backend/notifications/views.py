from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from common import clock
from notifications.models import Message


class MessageSeenView(APIView):
    permission_classes = [only(Role.LEARNER)]

    @extend_schema(request=None, responses={204: None})
    def post(self, request, message_id):
        owned = Message.objects.filter(person_id=request.user.person_id)
        message = get_object_or_404(owned, pk=message_id)
        owned.filter(pk=message.pk, seen_at=None).update(seen_at=clock.now())
        return Response(status=204)
