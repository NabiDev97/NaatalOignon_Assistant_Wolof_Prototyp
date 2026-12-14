from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status

from .services.pipeline import (
    process_voice_message, VoiceConfigurationError, VoiceProviderError
)

class VoiceMessageView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        audio = request.FILES.get("audio")
        if not audio:
            return Response({"detail": "Fichier audio manquant."}, status=status.HTTP_400_BAD_REQUEST)
        if audio.size > 8 * 1024 * 1024:
            return Response({"detail": "Enregistrement trop volumineux. Faites un message plus court."}, status=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
        try:
            result = process_voice_message(audio.read(), audio.name, getattr(request.user, "role", "producer"))
            return Response(result)
        except VoiceConfigurationError as exc:
            return Response({"detail": str(exc), "code": "VOICE_NOT_CONFIGURED"}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except VoiceProviderError as exc:
            return Response({"detail": str(exc), "code": "VOICE_PROVIDER_ERROR"}, status=status.HTTP_502_BAD_GATEWAY)
