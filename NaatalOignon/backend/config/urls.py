from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse
from accounts.commission_views import CommissionSummaryView, ConfirmSaleView, ConfirmStorageDepositView, VerifyTransportPaymentView
from accounts.auth_views import LoginView, MeView

def health(request):
    return JsonResponse({'status':'ok','application':'NaatalOignon','stage':'voice-assistant-prototype'})

urlpatterns=[
 path('api/voice/', include('voice_assistant.urls')),
 path('admin/',admin.site.urls), path('api/health/',health), path('api/auth/login/',LoginView.as_view()), path('api/auth/me/',MeView.as_view()),
 path('api/admin/commissions/summary/',CommissionSummaryView.as_view()),
 path('api/events/sales/confirm/',ConfirmSaleView.as_view()),
 path('api/events/storage/deposit-confirm/',ConfirmStorageDepositView.as_view()),
 path('api/events/transport/payment-verify/',VerifyTransportPaymentView.as_view()),
]
