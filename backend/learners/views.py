from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from common.errors import ErrorSerializer
from learners import journey, services, sharing
from learners.models import Person
from learners.serializers import (
    DirectoryQuerySerializer,
    LearnerListSerializer,
    ProfileInputSerializer,
    ProfileSerializer,
    SearchQuerySerializer,
    SearchResultSerializer,
    SharedProgressSerializer,
    ShareLinkSerializer,
)


class ShareLinkView(APIView):
    permission_classes = [only(Role.LEARNER)]

    @extend_schema(request=None, responses={201: ShareLinkSerializer})
    def post(self, request):
        url = sharing.change_link(request.user.person_id, create=True)
        return Response({"url": url}, status=201, headers={"Cache-Control": "no-store"})

    @extend_schema(responses={204: None})
    def delete(self, request):
        sharing.change_link(request.user.person_id, create=False)
        return Response(status=204)


class SharedView(APIView):
    authentication_classes = []
    permission_classes = []

    @extend_schema(responses={200: SharedProgressSerializer, 410: ErrorSerializer})
    def get(self, request, token):
        return Response(SharedProgressSerializer(sharing.shared(token)).data,
                        headers={"Cache-Control": "no-store"})


class ProfileView(APIView):
    permission_classes = [only(Role.LEARNER, Role.OFFICE)]

    @extend_schema(responses=ProfileSerializer)
    def get(self, request, learner_id):
        person = get_object_or_404(Person, pk=learner_id)
        return Response(ProfileSerializer(services.profile(person)).data)

    @extend_schema(request=ProfileInputSerializer, responses=ProfileSerializer)
    def put(self, request, learner_id):
        person = get_object_or_404(Person, pk=learner_id)
        data = ProfileInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        updated = services.save_profile(person, **data.validated_data)
        return Response(ProfileSerializer(updated).data)


class LearnerListView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(parameters=[DirectoryQuerySerializer], responses=LearnerListSerializer(many=True))
    def get(self, request):
        query = DirectoryQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        rows = journey.directory(**query.validated_data)
        return Response(LearnerListSerializer(rows, many=True).data)


class SearchView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(parameters=[SearchQuerySerializer], responses=SearchResultSerializer(many=True))
    def get(self, request):
        query = SearchQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        rows = journey.search(query.validated_data.get("q", ""))
        return Response(SearchResultSerializer(rows, many=True).data)
