# json made convert kanya sathi 
from rest_framework import serializers 
from .models import Product
from .models import ProductImage

class ProductImageSerializer(serializers.ModelSerializer):
    image = serializers.SerializerMethodField()  # Custom method to return absolute URL
    class Meta:
        model = ProductImage
        fields = ['entityKey','image']  # Remove 'entityKey' from response
    def get_image(self, obj):
        request = self.context.get('request')
        if obj.image and request is not None:
            return request.build_absolute_uri(obj.image.url)  # Convert to full URL
       
        
class ProductSerializer(serializers.ModelSerializer):
    images = ProductImageSerializer(many=True, read_only=True)  # Uses updated serializer
    class Meta:
        model = Product
        fields = ['entityKey', 'details', 'addedOn', 'addedBy', 'isApproved', 'isActive', 'isDeclined','images']
def create(self, validated_data):
    images_data = self.context['request'].FILES.getlist('images')  # Get the images from the request
    product = Product.objects.create(**validated_data)
        # Now save images if provided
    for image in images_data:
        ProductImage.objects.create(product=product, image=image)
    return product

    
class ListProductSerializer(serializers.ModelSerializer):
    # Including the images as a nested serializer
    images = ProductImageSerializer(many=True, read_only=True)
    class Meta:
        model = Product
        fields = ['entityKey', 'details', 'addedOn', 'addedBy', 'isApproved', 'isActive', 'isDeclined', 'images']