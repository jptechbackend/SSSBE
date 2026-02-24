from rest_framework import serializers
from .models import CustomUser
from rest_framework import serializers
from django.contrib.auth.models import User
from .models import PasswordResetToken
class CustomUserSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(source='user.email', read_only=True)
    
    class Meta:
        model = CustomUser
        fields = [
            'entityKey',
            'email',
            'roles',
            'phone',
            'firstName',
            'lastName',
            'companyName',
            'about',
            'address',
            'isActive',
            'isVerified',
            'isDeclined',
        ]
        read_only_fields = ['entityKey', 'email', 'isActive', 'isVerified', 'isDeclined']
    
    def to_representation(self, instance):
        """Add computed fields to response"""
        representation = super().to_representation(instance)
        
        # Add approved roles list
        representation['approvedRoles'] = [
            role['role'] for role in instance.roles if role.get('isApproved', False)
        ]
        
        # Add pending roles list
        representation['pendingRoles'] = [
            role['role'] for role in instance.roles if not role.get('isApproved', False)
        ]
        
        return representation


    
class ListUserSerializer(serializers.ModelSerializer):
    email = serializers.CharField(source='user.username')  # ✅ pulls from default User model       # Optional, if email is needed
    class Meta:
        model = CustomUser
        fields = ['entityKey', 'email', 'about', 'isApproved', 'role']

#Forgot password
class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()

class PasswordResetConfirmSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=255)
    new_password = serializers.CharField(min_length=8, write_only=True)