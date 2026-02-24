# Inquiry/serializers.py

from rest_framework import serializers
from .models import Enquiry

class EnquirySerializer(serializers.ModelSerializer):
    class Meta:
        model = Enquiry
        fields = '__all__'  # This will include all fields from the model, including 'entityKey'
# productEnquiry/serializers.py

from rest_framework import serializers
from .models import ProductEnquiry


class ProductEnquirySerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductEnquiry
        fields = "__all__"