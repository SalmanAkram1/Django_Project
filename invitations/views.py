from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.core.mail import send_mail
from django.utils import timezone
from .models import Invitation
from .serializers import InvitationCreateSerializer
from core.circuit import SimpleCircuitBreaker
from django.contrib.auth import get_user_model

@api_view(['POST'])
@permission_classes([AllowAny])
def create_invitation(request):
    serializer = InvitationCreateSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    inv = Invitation.objects.create(
        name=serializer.validated_data['name'],
        email=serializer.validated_data['email'],
        tenant=serializer.validated_data['tenant'],
        metadata={
            'ip': request.META.get('REMOTE_ADDR', ''),
            'note': serializer.validated_data.get('note', ''),
        }
    )

    send_mail(
        'Invitation',
        f'Use token: {inv.token}',
        'test@example.com',
        [inv.email],
    )
    return Response({'token': str(inv.token)}, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([AllowAny])
def accept_invitation(request, token):
    try:
        inv = Invitation.objects.get(token=token)
    except Invitation.DoesNotExist:
        return Response({'error': 'Invalid token'}, status=status.HTTP_404_NOT_FOUND)

    if inv.status != 'pending':
        return Response({'error': 'Not pending'}, status=status.HTTP_400_BAD_REQUEST)

    if inv.expiration_date < timezone.now():
        inv.status = 'expired'
        inv.save()
        return Response({'error': 'Expired'}, status=status.HTTP_400_BAD_REQUEST)

    # Expect a password in the request to create the user / set password
    password = request.data.get('password')
    if not password:
        return Response({'error': 'Password required'}, status=status.HTTP_400_BAD_REQUEST)

    User = get_user_model()
    # Create or update a user with the invitation email
    user, created = User.objects.get_or_create(email=inv.email, defaults={
        'username': inv.email,
    })
    user.set_password(password)
    user.save()

    inv.status = 'accepted'
    inv.save()
    return Response({'status': 'accepted', 'user_created': created}, status=status.HTTP_200_OK)


@api_view(['POST'])
def cancel_invitation(request, token):
    try:
        inv = Invitation.objects.get(token=token)
    except Invitation.DoesNotExist:
        return Response({'error': 'Invalid token'}, status=status.HTTP_404_NOT_FOUND)

    inv.status = 'cancelled'
    inv.save()
    return Response({'status': 'cancelled'}, status=status.HTTP_200_OK)


def failing_service():
    raise Exception("Billing API down!")

@api_view(['GET'])
def test_circuit(request):
    breaker = SimpleCircuitBreaker("billing-api")
    try:
        breaker.call(failing_service)
    except Exception as e:
        return Response({'error': str(e)})
    return Response({'ok': True})