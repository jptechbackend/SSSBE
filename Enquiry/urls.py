# Enquiry/urls.py

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .ViewsetEnquiry import EnquiryViewSet

router = DefaultRouter()
router.register('', EnquiryViewSet, basename='Enquiry')

urlpatterns = [
    path('', include(router.urls)),  # This will include the viewset URLs
]
