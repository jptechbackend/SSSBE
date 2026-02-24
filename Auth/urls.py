from django.urls import path,include
from .ViewsetAuth import UserViewSet
from rest_framework import routers
router = routers.SimpleRouter()
router.register('', UserViewSet, basename="User")
urlpatterns = [
    path('', include(router.urls)), 
] 

