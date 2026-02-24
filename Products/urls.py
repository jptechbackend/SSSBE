from django.urls import path,include
from .ViewsetProduct import ProductViewSet
from rest_framework import routers
router = routers.SimpleRouter()
router.register('', ProductViewSet, basename="User")
urlpatterns = [
    path('', include(router.urls)), 
] 