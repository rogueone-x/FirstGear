from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from automation.attention import attention_items
from automation.serializers import AttentionItemSerializer


class AttentionView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(responses=AttentionItemSerializer(many=True))
    def get(self, request):
        return Response(AttentionItemSerializer(attention_items(), many=True).data)
