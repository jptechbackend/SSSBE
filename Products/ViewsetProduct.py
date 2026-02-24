from rest_framework.response import Response
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
# from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework import viewsets
from .models import Product, ProductImage
from .serializer import ProductSerializer, ListProductSerializer,ProductImageSerializer
from rest_framework import status
# from Auth.permissions import IsSuperAdmin


class ProductViewSet(viewsets.ModelViewSet):
    # authentication_classes = [JWTAuthentication]
    # permission_classes = [IsAuthenticated]

    queryset = Product.objects.all()  
    serializer_class = ProductSerializer

    # List all products with optional filter for status

    def retrieve(self, request, pk=None):
        try:
            product = Product.objects.get(entityKey=pk)
            serializer = ProductSerializer(product, context={'request': request}) 
            return Response(serializer.data)
        except Product.DoesNotExist:
            return Response({"detail": "Product not found"}, status=status.HTTP_404_NOT_FOUND)
         
    def create(self, request, *args, **kwargs):
        serializer = ProductSerializer(data=request.data, context={'request': request})
        try:
            if not request.data.get('details'):
                return Response(
                    {'message': 'Product details not added: they are required', 'status': status.HTTP_400_BAD_REQUEST},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if not request.data.get('addedBy'):
                return Response(
                    {'message': 'Added_by field is required', 'status': status.HTTP_400_BAD_REQUEST},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if serializer.is_valid():
                product = serializer.save()
                images = request.FILES.getlist('images')
                if not images:
                    return Response(
                        {'message': 'No images added for the product', 'status': status.HTTP_400_BAD_REQUEST},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                for image in images:
                    ProductImage.objects.create(product=product, image=image)
                return Response(
                    {'message': 'Product created successfully', 'product': ProductSerializer(product, context={'request': request}).data},
                    status=status.HTTP_201_CREATED
                )
        except Exception as e:
            return Response(
                {'message': f'Unexpected error: {str(e)}', 'status': status.HTTP_500_INTERNAL_SERVER_ERROR},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['patch'])                
    def partialUpdate(self, request, pk=None):
        try:
            product = Product.objects.get(entityKey=pk)
            data = request.data.copy()
            if 'image' in data:
                del data['images']
            serializer = ProductSerializer(product, data=data, partial=True)
            if serializer.is_valid():
                # Save the product with the updated data
                serializer.save()
                return Response(
                    {'message': 'Product updated successfully', 'product': serializer.data, 'status': status.HTTP_200_OK},
                    status=status.HTTP_200_OK
                )           
        except Product.DoesNotExist:
            # Return 404 if product is not found
            return Response(
                {'message': 'Product not found', 'status': status.HTTP_404_NOT_FOUND},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            # Handle any unexpected errors with a generic error message
            return Response(
                {'message': f'Unexpected error: {str(e)}', 'status': status.HTTP_500_INTERNAL_SERVER_ERROR},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            ) 


    def destroy(self, request, pk=None):
        try:
            product = Product.objects.get(entityKey=pk)
            product.delete()
            return Response({"detail": "Product deleted successfully"}, status=status.HTTP_204_NO_CONTENT)
        except Product.DoesNotExist:
            return Response({"detail": "Product not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response(
                {"message": f"Unexpected error: {str(e)}", "status": status.HTTP_500_INTERNAL_SERVER_ERROR},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )  

    @action(detail=False, methods=['post'])
    # @permission_classes([IsAuthenticated, IsSuperAdmin])
    def approveProduct(self, request):
        try:
            isApproved = request.data.get('isApproved')
            entityKey = request.data.get('entityKey')
            if isApproved is None:
                return Response(
                    {'message': 'isApproved parameter is required', 'status': status.HTTP_400_BAD_REQUEST},
                    status=status.HTTP_400_BAD_REQUEST
                )        
            if not entityKey:
                return Response(
                    {'message': 'entityKey parameter is required', 'status': status.HTTP_400_BAD_REQUEST},
                    status=status.HTTP_400_BAD_REQUEST
                )
            try:
                product = Product.objects.get(entityKey=entityKey)
            except Product.DoesNotExist:
                return Response(
                    {'message': 'Product not found', 'status': status.HTTP_404_NOT_FOUND},
                    status=status.HTTP_404_NOT_FOUND
                )
            if product.isApproved and isApproved:
                return Response(
                    {'message': 'This product is already approved', 'status': status.HTTP_400_BAD_REQUEST},
                    status=status.HTTP_400_BAD_REQUEST
                )
            product.isApproved = isApproved
            product.isDeclined = not isApproved  # Assuming declining a product means setting isDeclined to True
            product.save()
            return Response(
                {'message': 'Product verification status updated successfully', 'status': status.HTTP_200_OK},
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {'message': f'Unexpected error: {str(e)}', 'status': status.HTTP_500_INTERNAL_SERVER_ERROR},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )  
        
    @action(detail=False, methods=['post'])
    # @permission_classes([IsAuthenticated, IsSuperAdmin])
    def activeProduct(self, request):
        try:
            isActive = request.data.get('isActive')
            entityKey = request.data.get('entityKey')

            if isActive is None:
                return Response({'error': 'IsActive parameter is required'}, status=status.HTTP_400_BAD_REQUEST)
            if entityKey is None:
                return Response({'error': 'EntityKey parameter is required'}, status=status.HTTP_400_BAD_REQUEST)

            # Retrieve user first
            try:
                product = Product.objects.get(pk=entityKey)
            except Product.DoesNotExist:
                return Response({'error': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)

            # Now safely check `user.isActive`
            if product.isActive and isActive:
                return Response({'error': 'This product is already active'}, status=status.HTTP_400_BAD_REQUEST)

            product.isActive = isActive
            product.save()
            return Response({'message': 'IsActive status updated successfully'}, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)        
                
    @action(detail=False, methods=['post'])
    def declineProduct(self, request):
        try:
            entityKey = request.data.get('entityKey', None)
            isDeclined = request.data.get('isDeclined', None)
            
            if isDeclined is None:
                return Response({'error': 'isDeclined parameter is required'}, status=status.HTTP_400_BAD_REQUEST) 
                     
            try:
                product = Product.objects.get(entityKey=entityKey)
            except Product.DoesNotExist:
                return Response({'error': 'Product not found'}, status=status.HTTP_404_NOT_FOUND)
            
            if product.isDeclined and isDeclined:
               return Response({'error': 'This product is already declined '}, status=status.HTTP_400_BAD_REQUEST)
            
            if isDeclined:
                product.isApproved = False
                product.isDeclined = isDeclined  # Assuming you have an isDeclined field in your model
                product.save()
                return Response({'message': 'Product declined status updated successfully'}, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)        
        
    @action(detail=True, methods=['delete'])    
    def deleteImage(self, request, pk=None):
        try:
            image = ProductImage.objects.get(entityKey=pk)
            image.delete()
            return Response(
                {"message": "Image deleted successfully", "status": status.HTTP_204_NO_CONTENT},
                status=status.HTTP_204_NO_CONTENT
            )
        except ProductImage.DoesNotExist:
            return Response(
                {"message": "Image not found", "status": status.HTTP_404_NOT_FOUND},
                status=status.HTTP_404_NOT_FOUND
            )       
        except Exception as e:
            return Response(
                {"message": f"Unexpected error: {str(e)}", "status": status.HTTP_500_INTERNAL_SERVER_ERROR},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )        
    
    @action(detail=True, methods=['patch'])
    def updateImage(self, request, pk=None):
        try:
            product = Product.objects.get(entityKey=pk)
            image_entity_key = request.data.get('entityKey', None)
            new_image = request.FILES.get('image', None)

            if not image_entity_key or not new_image:
                return Response({"error": "Both 'entityKey' and 'image' are required."}, status=status.HTTP_400_BAD_REQUEST)

            product_image = ProductImage.objects.filter(entityKey=image_entity_key, product=product).first()

            if not product_image:
                return Response({"error": "Image not found for this product."}, status=status.HTTP_404_NOT_FOUND)

            product_image.image = new_image
            product_image.save()

            updated_image_data = ProductImageSerializer(product_image, context={'request': request}).data
            return Response({
                "message": "Image updated successfully",
                "updated_image": updated_image_data
            }, status=status.HTTP_200_OK)

        except Product.DoesNotExist:
            return Response({"detail": "Product not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        

    #  Superadmin product list   
    @action(detail=False, methods=['post'])
    def superadminProductList(self, request):
        try:
            user_role =  request.data.get('role') 
            if user_role != "SuperAdmin":
                return Response({'error': 'You are not authorized to access this API.'}, status=status.HTTP_403_FORBIDDEN)

            filters = {}

            addedBy = request.data.get('addedBy', None)
            isApproved = request.data.get('isApproved', None)

            products = Product.objects.all()

            if addedBy:
                filters['addedBy'] = addedBy 

            if isApproved is not None:
                filters['isApproved'] = isApproved  

            products = products.filter(**filters)

            if not products.exists():
                return Response({'error': 'No products found.'}, status=status.HTTP_404_NOT_FOUND)

            serializer = ListProductSerializer(products, many=True, context={'request': request})
            return Response({ 'message': 'Products retrieved successfully.', 'products': serializer.data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
    #distributor product list 
    @action(detail=False, methods=['post'])
    def distributorProductList(self, request):
        try:
            role = request.data.get('role')
            added_by = request.data.get('addedBy') 

            if role.lower() != "distributor":
                return Response({
                    'error': 'Unauthorized role. Only Distributors can access this API.'
                }, status=status.HTTP_403_FORBIDDEN)

            if not added_by:
                return Response({
                    'error': 'Missing "addedBy" field to identify distributor.'
                }, status=status.HTTP_400_BAD_REQUEST)

            products = Product.objects.filter(addedBy=added_by)

            if not products.exists():
                return Response({
                    'message': 'No products found for this distributor.'
                }, status=status.HTTP_404_NOT_FOUND)

            serializer = ProductSerializer(products, many=True,context={'request': request})
            return Response({
                'message': 'Distributor products fetched successfully.',
                'products': serializer.data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
    # Vendor  product list
    @action(detail=False, methods=['post'])
    def vendorProductList(self, request):
        try:
            role = request.data.get('role')

            if role is None or role.lower() != "vendor":
                return Response({
                    'error': 'Unauthorized role. Only Vendors can access this API.'
                }, status=status.HTTP_403_FORBIDDEN)

            approved_products = Product.objects.filter(isApproved=True)

            if not approved_products.exists():
                return Response({
                    'message': 'No products available to display.'
                }, status=status.HTTP_404_NOT_FOUND)

            serializer = ProductSerializer(approved_products, many=True,context={'request': request})
            return Response({
                'message': ' Products fetched successfully.',
                'products': serializer.data
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
   

        
    
      