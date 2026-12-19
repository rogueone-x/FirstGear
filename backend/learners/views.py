from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from learners import services
from learners.models import Person
from learners.serializers import LearnerListSerializer, ProfileInputSerializer, ProfileSerializer
from licensing.services import licence_summary
from learning.practice import theory_ready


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

    @extend_schema(responses=LearnerListSerializer(many=True))
    def get(self, request):
        rows = [
            {
                "id": person.pk,
                "name": person.name,
                "phone": person.phone,
                "licence_dates": licence_summary(person),
                "theory_ready": theory_ready(person.pk),
            }
            for person in Person.objects.order_by("name", "pk")
        ]
        return Response(LearnerListSerializer(rows, many=True).data)
