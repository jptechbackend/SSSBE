# Enquiry/views.py

from rest_framework import viewsets
from .models import Enquiry, ProductEnquiry
from .serializers import EnquirySerializer, ProductEnquirySerializer
from rest_framework import status
from rest_framework.response import Response
from rest_framework.decorators import action

class EnquiryViewSet(viewsets.ModelViewSet):
    queryset = Enquiry.objects.all()
    serializer_class = EnquirySerializer
    # This method handles creating a new Enquiry
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            serializer.save()  # Save the new Enquiry to the database
            return Response(
                {"message": "Enquiry created successfully", "data": serializer.data},
                status=status.HTTP_201_CREATED
            )
        return Response(
            {"message": "Invalid data", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )

    def list(self, request, *args, **kwargs):
        """
        List all enquiries, or filter by entity_key if provided.
        """
        entity_key = request.query_params.get('entity_key', None)
        if entity_key:
            enquiries = Enquiry.objects.filter(entity_key=entity_key)
        else:
            enquiries = Enquiry.objects.all()
        serializer = self.get_serializer(enquiries, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'])
    def getEnquiryCount(self, request):
        """
        Return the count of all enquiries.
        """
        entity_key = request.query_params.get('entity_key', None)
        if entity_key:
            count = Enquiry.objects.filter(entity_key=entity_key).count()
        else:
            count = Enquiry.objects.count()
        return Response({"count": count}, status=status.HTTP_200_OK)
class ProductEnquiryViewSet(viewsets.ModelViewSet):
    queryset = ProductEnquiry.objects.all()
    serializer_class = ProductEnquirySerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Response(
                {"message": "Product enquiry created successfully", "data": serializer.data},
                status=status.HTTP_201_CREATED
            )

        return Response(
            {"message": "Invalid data", "errors": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST
        )

    @action(detail=False, methods=['get'])
    def count(self, request):
        count = ProductEnquiry.objects.count()
        return Response({"count": count})`