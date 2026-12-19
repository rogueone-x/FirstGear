from django.http import FileResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema, extend_schema_field
from rest_framework import serializers
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from common.errors import not_allowed
from documents import services
from documents.models import Document


@extend_schema_field(OpenApiTypes.BINARY)
class ImageUpload(serializers.FileField):
    pass


class UploadSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=(*Document.KINDS, "signature"))
    file = ImageUpload()


class DocumentSerializer(serializers.Serializer):
    id = serializers.CharField()
    kind = serializers.CharField()
    checked_at = serializers.DateTimeField(allow_null=True)
    checked_by = serializers.EmailField(source="checked_by.email", allow_null=True)


class JoiningSerializer(serializers.Serializer):
    course = serializers.CharField(allow_null=True)
    signed_at = serializers.DateTimeField(allow_null=True)
    documents = DocumentSerializer(many=True)


class DocumentsView(APIView):
    permission_classes = [only(Role.LEARNER, Role.OFFICE)]
    parser_classes = [MultiPartParser]

    @extend_schema(responses=JoiningSerializer)
    def get(self, request, learner_id):
        return Response(JoiningSerializer(services.summary(learner_id)).data)

    @extend_schema(request=UploadSerializer, responses={201: None})
    def post(self, request, learner_id):
        data = UploadSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        if data.validated_data["kind"] == "signature" and request.user.role != Role.LEARNER:
            raise not_allowed()
        services.upload(learner_id, **data.validated_data)
        return Response(status=201)


class FileView(APIView):
    permission_classes = [only(Role.LEARNER, Role.OFFICE)]

    @extend_schema(operation_id="download_document", responses={(200, "application/octet-stream"): OpenApiTypes.BINARY})
    def get(self, request, learner_id, kind):
        file = services.private_file(learner_id, kind)
        return FileResponse(file.open("rb"), as_attachment=True, headers={"Cache-Control": "private, no-store"})


class CheckView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=None, responses={204: None})
    def post(self, request, document_id):
        services.check(document_id, request.user)
        return Response(status=204)
