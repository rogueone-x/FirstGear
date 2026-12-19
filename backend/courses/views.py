from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Role
from accounts.permissions import only
from courses import services
from courses.models import Course
from finance.models import Payment


class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = ["code", "name", "price_paise", "included_lessons"]


class EnrolInputSerializer(serializers.Serializer):
    course = serializers.SlugField()
    email = serializers.EmailField(required=False, max_length=254)
    lessons = serializers.IntegerField(required=False, min_value=1, max_value=32767)
    payment_method = serializers.ChoiceField(choices=Payment.Method.choices, required=False)


class EnrolledSerializer(serializers.Serializer):
    id = serializers.CharField()
    price_paise = serializers.IntegerField()
    included_lessons = serializers.IntegerField()
    email_sent = serializers.BooleanField()


class CoursesView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(responses=CourseSerializer(many=True))
    def get(self, request):
        return Response(CourseSerializer(Course.objects.order_by("pk"), many=True).data)


class EnrolView(APIView):
    permission_classes = [only(Role.OFFICE)]

    @extend_schema(request=EnrolInputSerializer, responses={201: EnrolledSerializer})
    def post(self, request, learner_id):
        form = EnrolInputSerializer(data=request.data)
        form.is_valid(raise_exception=True)
        result = services.enrol(learner_id, request.user, **form.validated_data)
        return Response(EnrolledSerializer(result).data, status=201)
