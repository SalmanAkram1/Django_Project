from rest_framework import serializers

class InvitationCreateSerializer(serializers.Serializer):
    name = serializers.CharField()
    email = serializers.EmailField()
    tenant = serializers.CharField()
    note = serializers.CharField(required=False, default='')