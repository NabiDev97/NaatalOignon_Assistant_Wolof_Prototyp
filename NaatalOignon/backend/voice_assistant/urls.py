from django.urls import path
from .views import VoiceMessageView

urlpatterns = [path("message/", VoiceMessageView.as_view(), name="voice-message")]
