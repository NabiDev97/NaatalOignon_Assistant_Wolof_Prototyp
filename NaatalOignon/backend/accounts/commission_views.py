from django.db import transaction
from django.db.models import Sum, Count
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from .models import CommissionEntry, SaleEvent, StorageDepositEvent, TransportPaymentEvent
from .commission_services import record_sale_commission, record_storage_commission, record_transport_commission

class CommissionSummaryView(APIView):
    permission_classes = [IsAdminUser]
    def get(self, request):
        rows = CommissionEntry.objects.values('service','status').annotate(total=Sum('amount_fcfa'), count=Count('id'))
        return Response({'currency':'FCFA','rules':{'sale_fcfa_per_bag':200,'storage_fcfa_per_bag':25,'transport_percent':5},'entries':list(rows)})

class ConfirmSaleView(APIView):
    permission_classes = [IsAuthenticated]
    @transaction.atomic
    def post(self, request):
        if request.user.role not in ('producer','wholesaler','admin'):
            return Response({'detail':'Profil non autorisé à confirmer cette vente.'}, status=403)
        ref=str(request.data.get('reference_id','')).strip()
        bags=request.data.get('bags_sold')
        if not ref or len(ref)>100 or not isinstance(bags,int) or isinstance(bags,bool) or bags<=0:
            return Response({'detail':'reference_id et bags_sold entier positif sont obligatoires.'}, status=400)
        event, created = SaleEvent.objects.get_or_create(reference_id=ref, defaults={'bags_sold':bags,'confirmed_by':request.user})
        if not created and event.bags_sold != bags:
            return Response({'detail':'Cette référence existe déjà avec une quantité différente.'}, status=409)
        entry, _ = record_sale_commission(sale_id=ref, bags_sold=bags)
        return Response({'event':ref,'commission_fcfa':entry.amount_fcfa,'created':created}, status=201 if created else 200)

class ConfirmStorageDepositView(APIView):
    permission_classes = [IsAuthenticated]
    @transaction.atomic
    def post(self, request):
        if request.user.role not in ('storage_manager','admin'):
            return Response({'detail':'Seul le responsable stockage peut confirmer le dépôt physique.'}, status=403)
        ref=str(request.data.get('reference_id','')).strip()
        bags=request.data.get('bags_deposited')
        if not ref or len(ref)>100 or not isinstance(bags,int) or isinstance(bags,bool) or bags<=0:
            return Response({'detail':'reference_id et bags_deposited entier positif sont obligatoires.'}, status=400)
        event, created = StorageDepositEvent.objects.get_or_create(reference_id=ref, defaults={'bags_deposited':bags,'confirmed_by':request.user})
        if not created and event.bags_deposited != bags:
            return Response({'detail':'Cette référence existe déjà avec une quantité différente.'}, status=409)
        entry, _ = record_storage_commission(deposit_id=ref, bags_deposited=bags)
        return Response({'event':ref,'commission_fcfa':entry.amount_fcfa,'created':created}, status=201 if created else 200)

class VerifyTransportPaymentView(APIView):
    """Restricted to staff until a real payment-provider webhook is connected."""
    permission_classes = [IsAdminUser]
    @transaction.atomic
    def post(self, request):
        ref=str(request.data.get('reference_id','')).strip()
        amount=request.data.get('amount_paid_fcfa')
        if not ref or len(ref)>100 or not isinstance(amount,int) or isinstance(amount,bool) or amount<=0:
            return Response({'detail':'reference_id et amount_paid_fcfa entier positif sont obligatoires.'}, status=400)
        event, created = TransportPaymentEvent.objects.get_or_create(reference_id=ref, defaults={'amount_paid_fcfa':amount,'verified_by':request.user})
        if not created and event.amount_paid_fcfa != amount:
            return Response({'detail':'Cette référence existe déjà avec un montant différent.'}, status=409)
        entry, _ = record_transport_commission(payment_id=ref, amount_paid_fcfa=amount)
        return Response({'event':ref,'commission_fcfa':entry.amount_fcfa,'created':created}, status=201 if created else 200)
