from rest_framework import serializers


class DayQuerySerializer(serializers.Serializer):
    date = serializers.DateField(required=False)


class DayRefSerializer(serializers.Serializer):
    id = serializers.CharField()
    name = serializers.CharField()


class DayIntervalSerializer(serializers.Serializer):
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()


class DayShiftSerializer(DayIntervalSerializer):
    breaks = DayIntervalSerializer(many=True)


class DayVehicleSerializer(DayRefSerializer):
    type = serializers.CharField()
    out_of_service = serializers.BooleanField()
    outages = DayIntervalSerializer(many=True)


class DayInstructorSerializer(DayRefSerializer):
    shifts = DayShiftSerializer(many=True)
    leave = DayIntervalSerializer(many=True)


class DayLessonSerializer(serializers.Serializer):
    id = serializers.CharField()
    learner = DayRefSerializer()
    instructor = DayRefSerializer()
    vehicle = DayRefSerializer()
    kind = serializers.CharField()
    status = serializers.CharField()
    starts_at = serializers.DateTimeField()
    ends_at = serializers.DateTimeField()
    pickup_starts_at = serializers.DateTimeField(allow_null=True)
    pickup_address = serializers.CharField(allow_null=True)
    note = serializers.CharField()


class DaySerializer(serializers.Serializer):
    date = serializers.DateField()
    now = serializers.DateTimeField()
    vehicles = DayVehicleSerializer(many=True)
    instructors = DayInstructorSerializer(many=True)
    lessons = DayLessonSerializer(many=True)
