# network/serializers.py
from .models import CsvLocal
from rest_framework import serializers
from network.models import Switches


class SwitchesSerializer(serializers.ModelSerializer):
    localizacao = serializers.StringRelatedField()

    class Meta:
        model = Switches
        fields = "__all__"