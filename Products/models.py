from django.db import models
import uuid

class Product(models.Model):
    entityKey = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    details = models.JSONField(default=dict)
    addedOn = models.DateTimeField(auto_now_add=True)
    addedBy = models.CharField(max_length=100)
    isApproved = models.BooleanField(default=False)
    isActive = models.BooleanField(default=True) 
    isDeclined = models.BooleanField(default=False)
    
class ProductImage(models.Model):
    entityKey = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    product = models.ForeignKey(Product, related_name='images', on_delete=models.CASCADE)
    image = models.ImageField(upload_to="images/")
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"Image {self.id} for Product {self.product.entityKey}"