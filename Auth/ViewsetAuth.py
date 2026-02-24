import sys
from rest_framework import status, viewsets
from rest_framework.response import Response
from django.db import IntegrityError
from rest_framework.decorators import action,permission_classes
from rest_framework.permissions import IsAuthenticated
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from django.core.exceptions import ObjectDoesNotExist
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from .models import CustomUser,EmailOTP, PasswordResetToken
from .serializers import CustomUserSerializer, ListUserSerializer,PasswordResetRequestSerializer,PasswordResetConfirmSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from .utils import decrypt_text, send_otp_email, sendResetEmail

import random
# from rest_framework_simplejwt.authentication import JWTAuthentication
# from .permissions import IsSuperAdmin

class UserViewSet(viewsets.ModelViewSet):
    queryset = CustomUser.objects.all()
    serializer_class = CustomUserSerializer
   
    def createJWTTokens(self, user):
        refresh = RefreshToken.for_user(user)
        return {
            'refresh': str(refresh),
            'access': str(refresh.access_token),
        }

    @action(detail=False, methods=['post'])
    def signup(self, request):
        try:
            email = request.data.get('email')
            password = request.data.get('password')
            role = request.data.get('role')  # Single role or list of roles
            phone = request.data.get('phone')
            firstName = request.data.get('firstName')
            lastName = request.data.get('lastName')
            companyName = request.data.get('companyName')
            address = request.data.get('address')
            about = request.data.get('about', '')

            # Validation
            if not email or not password:
                return Response({'error': 'Email and password are required'}, status=status.HTTP_400_BAD_REQUEST)
            
            if not role:
                return Response({'error': 'Role is required'}, status=status.HTTP_400_BAD_REQUEST)

            # Check if user already exists
            if User.objects.filter(username=email).exists():
                return Response({'error': f'User with email "{email}" already exists'}, status=status.HTTP_409_CONFLICT)
            

            with transaction.atomic():
                # Create Django User
                user = User.objects.create_user(username=email, email=email, password=password)
                
                # Prepare roles JSON
                # Handle both single role (string) and multiple roles (list)
                if isinstance(role, str):
                    roles_list = [{"role": role, "isApproved": False}]
                elif isinstance(role, list):
                    roles_list = [{"role": r, "isApproved": False} for r in role]
                else:
                    raise ValueError("Role must be a string or list of strings")
                
                # Check if any role is SuperAdmin and auto-approve
                is_superadmin = False
                for role_obj in roles_list:
                    if role_obj['role'] == 'SuperAdmin':
                        role_obj['isApproved'] = True
                        is_superadmin = True
                
                # Create CustomUser
                custom_user = CustomUser.objects.create(
                    user=user,
                    firstName=firstName,
                    lastName=lastName,
                    companyName=companyName,
                    phone=phone,
                    address=address,
                    about=about,
                    roles=roles_list,
                    isActive=is_superadmin,  # Auto-activate SuperAdmin
                    isVerified=is_superadmin  # Auto-verify SuperAdmin (skip OTP)
                )
                
                # Only send OTP if NOT SuperAdmin
                if not is_superadmin:
                    otp_code = str(random.randint(100000, 999999))
                    expires_at = timezone.now() + timedelta(minutes=10)
                    EmailOTP.objects.create(user=custom_user, code=otp_code, expires_at=expires_at)
                    
                    email_sent = send_otp_email(email, otp_code)
                    
                    if not email_sent:
                        raise Exception("Failed to send OTP email")
                    
                    message = 'User created successfully, OTP is sent to your email'
                else:
                    message = 'SuperAdmin created successfully and auto-approved'
            
            # Success response after transaction commits
            return Response({
                'message': message,
                'user': CustomUserSerializer(custom_user).data
            }, status=status.HTTP_201_CREATED)
            
        except IntegrityError as e:
            print(f'IntegrityError on line {sys.exc_info()[-1].tb_lineno}: {str(e)}')
            return Response({'error': 'Database integrity error: User may already exist'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            print(f'Error on line {sys.exc_info()[-1].tb_lineno}: {str(e)}')
            return Response({'error': f'An unexpected error occurred: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['post'])
    def login(self, request):
        email = request.data.get('email')
        password = request.data.get('password')
        
        if not email or not password:
            return Response({'error': 'Email and password are required'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Get user
            user = User.objects.get(username=email)
            custom_user = CustomUser.objects.get(user=user)
            
            # Check if user is SuperAdmin
            is_superadmin = custom_user.is_superadmin()
            
            # SuperAdmin bypasses verification and approval checks
            if not is_superadmin:
                # Check if user is verified (OTP verified)
                if not custom_user.isVerified:
                    return Response({
                        'error': 'Please verify your email first',
                        'requiresVerification': True
                    }, status=status.HTTP_403_FORBIDDEN)
                
                # Check if user is declined
                if custom_user.isDeclined:
                    return Response({'error': 'Your account has been declined by admin'}, status=status.HTTP_403_FORBIDDEN)
                
                # Check if at least one role is approved
                if not custom_user.has_approved_role():
                    return Response({
                        'error': 'Your account is pending approval. Contact admin',
                        'pendingApproval': True
                    }, status=status.HTTP_403_FORBIDDEN)
            
        except User.DoesNotExist:
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
        except CustomUser.DoesNotExist:
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
        
        # Authenticate user
        user = authenticate(username=email, password=password)
        
        if user is not None:
            # Update isActive on successful login
            if not custom_user.isActive:
                custom_user.isActive = True
                custom_user.save(update_fields=['isActive'])
            
            tokens = self.createJWTTokens(user)
            
            # Get approved roles for response
            approved_roles = [role['role'] for role in custom_user.roles if role.get('isApproved', False)]
            
            response = Response({
                'message': 'Login successful',
                'user': CustomUserSerializer(custom_user).data,
                'approvedRoles': approved_roles,
                'isSuperAdmin': is_superadmin
            }, status=status.HTTP_200_OK)
            response.set_cookie('access_token', tokens['access'], httponly=True, secure=False, samesite='Lax')
            response.set_cookie('refresh_token', tokens['refresh'], httponly=True, secure=False, samesite='Lax')
            return response
        else:
            return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)

    @action(detail=False, methods=['post'])
    def approveUser(self, request):
        """
        Admin API to approve user role (one at a time)

        """
        try:
            entityKey = request.data.get('entityKey')
            roleName = request.data.get('role')
            isApproved = request.data.get('isApproved')
            
            if not entityKey:
                return Response({'error': 'entityKey is required'}, status=status.HTTP_400_BAD_REQUEST)
            
            if not roleName:
                return Response({'error': 'role is required'}, status=status.HTTP_400_BAD_REQUEST)
            
            if isApproved is None:
                return Response({'error': 'isApproved is required'}, status=status.HTTP_400_BAD_REQUEST)
            
            custom_user = CustomUser.objects.get(entityKey=entityKey)
            
            # Find and update the role
            roleFound = False
            for role in custom_user.roles:
                if role['role'] == roleName:
                    role['isApproved'] = isApproved
                    roleFound = True
                    break
            
            if not roleFound:
                return Response({'error': f'Role "{roleName}" not found for this user'}, status=status.HTTP_404_NOT_FOUND)
            
            custom_user.save()
            
            return Response({
                'message': f'Role "{roleName}" {"approved" if isApproved else "rejected"} successfully',
                'user': CustomUserSerializer(custom_user).data
            }, status=status.HTTP_200_OK)
            
        except CustomUser.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            print(f'Error: {str(e)}')
            return Response({'error': f'An error occurred: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['patch'])
    def decline_user(self, request, pk=None):
        """
        Admin API to decline user
        """
        try:
            custom_user = self.get_object()
            custom_user.isDeclined = True
            custom_user.save()
            
            return Response({
                'message': 'User declined successfully',
                'user': CustomUserSerializer(custom_user).data
            }, status=status.HTTP_200_OK)
            
        except CustomUser.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

    @action(detail=False, methods=['post'])
    def verify_otp(self, request):
        """
        Verify OTP sent to email
        """
        try:
            email = request.data.get('email')
            otp_code = request.data.get('otp')
            
            if not email or not otp_code:
                return Response({'error': 'Email and OTP are required'}, status=status.HTTP_400_BAD_REQUEST)
            
            user = User.objects.get(username=email)
            custom_user = CustomUser.objects.get(user=user)
            
            # Get latest OTP
            otp = EmailOTP.objects.filter(user=custom_user).order_by('-created_at').first()
            
            if not otp:
                return Response({'error': 'No OTP found for this user'}, status=status.HTTP_404_NOT_FOUND)
            
            if otp.is_expired():
                return Response({'error': 'OTP has expired'}, status=status.HTTP_400_BAD_REQUEST)
            
            if otp.code != otp_code:
                return Response({'error': 'Invalid OTP'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Mark user as verified
            custom_user.isVerified = True
            custom_user.save(update_fields=['isVerified'])
            
            # Delete used OTP
            otp.delete()
            
            return Response({
                'message': 'Email verified successfully. Your account is pending approval.',
                'user': CustomUserSerializer(custom_user).data
            }, status=status.HTTP_200_OK)
            
        except User.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        except CustomUser.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({'error': f'An error occurred: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=True, methods=['patch'])
    def updateUser(self, request, pk=None):
        try:
            user = CustomUser.objects.get(pk=pk)
        except ObjectDoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        serializer = self.get_serializer(user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['delete'])
    def deleteUser(self, request, pk=None):
        try:
            user = CustomUser.objects.get(pk=pk)
            user.delete()
            return Response({'message': 'User deleted successfully'}, status=status.HTTP_204_NO_CONTENT)
        except ObjectDoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(
                {"message": f"Unexpected error: {str(e)}", "status": status.HTTP_500_INTERNAL_SERVER_ERROR},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            ) 
  
          
    @action(detail=False, methods=['post'])
    # @permission_classes([IsAuthenticated, IsSuperAdmin])
    def activeUser(self, request):
        try:
            isActive = request.data.get('isActive')
            entityKey = request.data.get('entityKey')
            if isActive is None:
                return Response({'error': 'IsActive parameter is required'}, status=status.HTTP_400_BAD_REQUEST)
            if entityKey is None:
                return Response({'error': 'EntityKey parameter is required'}, status=status.HTTP_400_BAD_REQUEST)
            try:
                user = CustomUser.objects.get(pk=entityKey)
            except CustomUser.DoesNotExist:
                return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
            if user.isActive and isActive:
                return Response({'error': 'This user is already active'}, status=status.HTTP_400_BAD_REQUEST)
            if user.role in ['Distributor', 'Vendor']:
                user.isActive = isActive
                user.save()
                return Response({'message': 'IsActive status updated successfully'}, status=status.HTTP_200_OK)
            else:
                return Response({'error': 'User role is not authorized for activation'}, status=status.HTTP_403_FORBIDDEN)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
           
    @action(detail=False, methods=['post'])
    def listUsers(self, request):
        try:
            users = CustomUser.objects.all()
            role = request.data.get('role')
            isApproved = request.data.get('isApproved')
            
            # Filter by role in JSON array
            if role:
                users = users.filter(roles__contains=[{"role": role}])
                
                # Filter by approval status for that role
                if isApproved is not None:
                    user_ids = [
                        user.entityKey for user in users 
                        if any(r['role'] == role and r.get('isApproved') == isApproved for r in user.roles)
                    ]
                    users = CustomUser.objects.filter(entityKey__in=user_ids)
            
            # Apply simple filters
            for field in ['isVerified', 'isActive', 'isDeclined']:
                value = request.data.get(field)
                if value is not None:
                    users = users.filter(**{field: value})
            
            # Exclude SuperAdmin if requested
            if request.data.get('excludeSuperAdmin'):
                exclude_ids = [u.entityKey for u in users if any(r['role'] == 'SuperAdmin' for r in u.roles)]
                users = users.exclude(entityKey__in=exclude_ids)
            
            if not users.exists():
                return Response({'message': 'No users found'}, status=status.HTTP_404_NOT_FOUND)
            
            return Response({
                'count': users.count(),
                'users': CustomUserSerializer(users, many=True).data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            print(f'Error: {str(e)}')
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    @action(detail=False, methods=['post'])
    def declineUser(self, request):
        try:
            entityKey = request.data.get('entityKey', None)
            isDeclined = request.data.get('isDeclined', None) 
            if isDeclined is None:
                return Response({'error': 'isDeclined parameter is required'}, status=status.HTTP_400_BAD_REQUEST) 
            if entityKey is None:
                return Response({'error': 'entityKey parameter is required'}, status=status.HTTP_400_BAD_REQUEST)                   
            try:
                user = CustomUser.objects.get(entityKey=entityKey)
            except user.DoesNotExist:
                return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
            
            if user.isDeclined and isDeclined:
               return Response({'error': 'This user is already declined '}, status=status.HTTP_400_BAD_REQUEST)        
            if isDeclined:
                user.isApproved = False
                user.isDeclined = isDeclined 
                user.save()
                return Response({'message': 'User declined status updated successfully'}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
             
    @action(detail=False, methods=['post'])
    def createSecondaryRole(self, request):
        email = request.data.get("email")
        secondaryRole = request.data.get("secondaryRole")   
        if not email:
            return Response({"error": "Email is required"}, status=status.HTTP_400_BAD_REQUEST)
        if not secondaryRole:
            return Response({"error": "Secondary role is required"}, status=status.HTTP_400_BAD_REQUEST)
        try:
            user = CustomUser.objects.get(user__username=email) 
        except CustomUser.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

        valid_roles = ['Distributor', 'Vendor']
        if secondaryRole not in valid_roles:
            return Response({"error": "Invalid secondary role"}, status=status.HTTP_400_BAD_REQUEST)

        if user.role == secondaryRole:
            return Response({"error": "Secondary role cannot be the same as the primary role"}, status=status.HTTP_400_BAD_REQUEST)

        user.secondaryRole = secondaryRole
        user.isMultiRole = True
        user.save()

        return Response({
            "message": "Secondary role assigned successfully",
            "user": {
                "email": user.user.username, "primaryRole": user.role, "secondaryRole": user.secondaryRole, "isMultiplyRole": user.isMultiRole
            }
        }, status=status.HTTP_200_OK)
    
    
    @action(detail=False, methods=['post'])
    def approveMultiRoleUser(self, request):
        try:
            isApproved = request.data.get('isMultiRoleApproved')
            entityKey = request.data.get('entityKey')
            if isApproved is None:
                return Response({'error': 'isMultiRoleApproved parameter is required'}, status=status.HTTP_400_BAD_REQUEST)
            if entityKey is None:
                return Response({'error': 'EntityKey parameter is required'}, status=status.HTTP_400_BAD_REQUEST)
            try:
                user = CustomUser.objects.get(pk=entityKey)
            except CustomUser.DoesNotExist:
                return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
            if not user.isMultiRole:
                return Response({'error': 'User does not have multiple roles'}, status=status.HTTP_400_BAD_REQUEST)
            if user.isMultiRoleApproved and isApproved:
                return Response({'error': 'This user’s second role is already approved'}, status=status.HTTP_400_BAD_REQUEST)
            user.isMultiRoleApproved = isApproved
            user.save()

            return Response({
                'message': 'MultiRole approval updated successfully',
                'user': {
                    'email': user.user.username, 'entityKey': user.pk, 'secondaryRole': user.secondaryRole,'isMultiplyRole': user.isMultiRole,
                    'isMultiRoleApproved': user.isMultiRoleApproved
                }
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['post'])
    def multiRoleLogin(self, request):
        email = request.data.get('email')
        password = request.data.get('password')
        selected_role = request.data.get('role')  # Role user wants to log in with 
        authenticated_user = False
        if not email or not password:
            return Response({'error': 'Email and password are required'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            email = decrypt_text(email)
            password = decrypt_text(password)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        try:
            user = CustomUser.objects.get(user__email=email)
            if not user.isMultiRole:
                return Response({'error': 'This user is not authorized for multi-role login.'}, status=status.HTTP_403_FORBIDDEN)
            if not user.isMultiRoleApproved:
                return Response({'error': 'Multi-role access not approved. Contact admin.'}, status=status.HTTP_403_FORBIDDEN)
            if not user.user.check_password(password):
                return Response({'error': 'Invalid credentials.'}, status=status.HTTP_401_UNAUTHORIZED)

            if not selected_role:
                roles = list(filter(None, [user.role, user.secondaryRole]))
                return Response({
                    'message': 'Multi-role user. Please select a role to log in.',
                    'available_roles': roles
                }, status=status.HTTP_200_OK)

            if selected_role in [user.role, user.secondaryRole]:
                authenticated_user = authenticate(username=email, password=password)
            else:
                return Response({'error': 'Invalid role selected.'}, status=status.HTTP_400_BAD_REQUEST)

            if authenticated_user:
                tokens = self.createJWTTokens(authenticated_user)
                response = Response({
                    'message': f'Login successful with role: {selected_role}',
                    'user': {
                        'entityKey': user.pk, 'email': authenticated_user.username,'role': selected_role,
                        'isMultiRole': user.isMultiRole, 'isMultiRoleApproved': user.isMultiRoleApproved
                    }
                }, status=status.HTTP_200_OK)
                response.set_cookie('access_token', tokens['access'], httponly=True, secure=False, samesite='Lax')
                response.set_cookie('refresh_token', tokens['refresh'], httponly=True, secure=False, samesite='Lax')
                return response
            else:
                return Response({'error': 'Authentication failed.'}, status=status.HTTP_401_UNAUTHORIZED)
        except CustomUser.DoesNotExist:
            return Response({'error': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
            
    @action(detail=False, methods=['post'])
    def verifyOtp(self, request):
        try:
            email = request.data.get('email')
            otp = request.data.get('otp')
            user = CustomUser.objects.get(user__email=email)
            otp_obj = EmailOTP.objects.filter(user=user, code=otp).last()

            if not otp_obj:
                return Response({'error': 'Invalid OTP'}, status=status.HTTP_400_BAD_REQUEST)

            if otp_obj.is_expired():
                return Response({'error': 'OTP expired'}, status=status.HTTP_400_BAD_REQUEST)
            user.isVerified = True
            user.save()

            return Response({
                "message": "User verified successfully! Your profile has been submitted to the SuperAdmin for approval."
            }, status=status.HTTP_200_OK)

        except CustomUser.DoesNotExist:
            return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)

        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
 
    # forgot password
    @action(detail=False, methods=['post'])
    def forgot_password(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email']
            try:
                user = CustomUser.objects.get(user__email=email)
            except CustomUser.DoesNotExist:
                 return Response({'error': 'User does not exist'}, status=status.HTTP_404_NOT_FOUND)
            token = PasswordResetToken.generate_token()
            expires_at = timezone.now() + timezone.timedelta(hours=1)

            PasswordResetToken.objects.create(
                user=user,
                token=token,
                expires_at=expires_at
            )

            reset_link = f"{settings.FRONTEND_URL}/reset-password/{token}/"

            # Use custom SMTP email sender
            email_sent = sendResetEmail(email, reset_link)

            if email_sent:
                return Response({'message': 'This email is registered, a password reset link has been sent.','token': token}, status=status.HTTP_200_OK)
            else:
                return Response({'error': 'Failed to send reset email. Please try again.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'])
    def reset_password(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        if serializer.is_valid():
            token = serializer.validated_data['token']
            new_password = serializer.validated_data['new_password']

            try:
                reset_token = PasswordResetToken.objects.get(token=token)
            except PasswordResetToken.DoesNotExist:
                return Response({'error': 'Invalid or expired token'}, status=status.HTTP_400_BAD_REQUEST)

            if reset_token.is_expired():
                reset_token.delete()  # Clean up expired tokens
                return Response({'error': 'Token expired'}, status=status.HTTP_400_BAD_REQUEST)

            user = reset_token.user.user
            user.set_password(new_password)
            user.save()

            reset_token.delete()  # Invalidate token

            return Response({'message': 'Password successfully reset.'}, status=status.HTTP_200_OK)        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

