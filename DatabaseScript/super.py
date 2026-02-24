from django.contrib.auth import get_user_model
from Auth.models import CustomUser
from django.db import transaction

User = get_user_model()

def createSuperadmin():
    email = "superadmin@sss.com"
    password = "Pass@1234"
    first_name = "Super"
    last_name = "Admin"

    if User.objects.filter(username=email).exists():
        print(f"User with email {email} already exists")
        return

    try:
        with transaction.atomic():
            # Create Django superuser
            user = User.objects.create_superuser(
                username=email,
                email=email,
                password=password
            )

            # Create CustomUser
            custom_user = CustomUser.objects.create(
                user=user,
                firstName=first_name,
                lastName=last_name,
                roles=[{"role": "SuperAdmin", "isApproved": True}],
                isActive=True,
                isVerified=True
            )

            print("SuperAdmin created successfully")
            print(f"Email: {email}")
            print(f"Password: {password}")
            print(f"Entity Key: {custom_user.entityKey}")

    except Exception as e:
        print(f"Error creating SuperAdmin: {e}")

createSuperadmin()
