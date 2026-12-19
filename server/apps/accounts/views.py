from rest_framework import generics, permissions
from rest_framework.throttling import AnonRateThrottle
from .serializers import CurrentUserSerializer, RegistrationSerializer

class RegistrationThrottle(AnonRateThrottle):
    scope = "registration"

class RegisterView(generics.CreateAPIView):
    serializer_class = RegistrationSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [RegistrationThrottle]

class CurrentUserView(generics.RetrieveUpdateAPIView):
    serializer_class = CurrentUserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user
