from django.test import TestCase
from .models import CommissionEntry
from .commission_services import record_sale_commission, record_storage_commission, record_transport_commission

class CommissionServiceTests(TestCase):
    def test_sale_and_storage_are_independent_and_can_cumulate(self):
        sale, created_sale = record_sale_commission(sale_id='sale-1', bags_sold=100)
        storage, created_storage = record_storage_commission(deposit_id='deposit-1', bags_deposited=100)
        self.assertTrue(created_sale and created_storage)
        self.assertEqual(sale.amount_fcfa, 20000)
        self.assertEqual(storage.amount_fcfa, 2500)
        self.assertEqual(CommissionEntry.objects.count(), 2)

    def test_same_event_is_not_charged_twice(self):
        first, created1 = record_sale_commission(sale_id='sale-2', bags_sold=10)
        second, created2 = record_sale_commission(sale_id='sale-2', bags_sold=10)
        self.assertTrue(created1)
        self.assertFalse(created2)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(CommissionEntry.objects.count(), 1)

    def test_transport_uses_only_paid_amount(self):
        entry, created = record_transport_commission(payment_id='payment-1', amount_paid_fcfa=100000)
        self.assertTrue(created)
        self.assertEqual(entry.amount_fcfa, 5000)

from rest_framework.test import APITestCase
from django.urls import reverse
from .models import User, SaleEvent, StorageDepositEvent, TransportPaymentEvent

class CommissionEventApiTests(APITestCase):
    def setUp(self):
        self.producer=User.objects.create_user(username='producer1',password='StrongTestPass!123',role='producer')
        self.manager=User.objects.create_user(username='manager1',password='StrongTestPass!123',role='storage_manager')
        self.staff=User.objects.create_user(username='staff1',password='StrongTestPass!123',role='admin',is_staff=True)

    def test_confirmed_sale_creates_one_commission(self):
        self.client.force_authenticate(self.producer)
        payload={'reference_id':'SALE-API-1','bags_sold':100}
        first=self.client.post('/api/events/sales/confirm/',payload,format='json')
        second=self.client.post('/api/events/sales/confirm/',payload,format='json')
        self.assertEqual(first.status_code,201)
        self.assertEqual(second.status_code,200)
        self.assertEqual(CommissionEntry.objects.filter(service='sale').count(),1)
        self.assertEqual(first.data['commission_fcfa'],20000)

    def test_only_storage_manager_can_confirm_physical_deposit(self):
        self.client.force_authenticate(self.producer)
        denied=self.client.post('/api/events/storage/deposit-confirm/',{'reference_id':'DEPOT-X','bags_deposited':50},format='json')
        self.assertEqual(denied.status_code,403)
        self.client.force_authenticate(self.manager)
        accepted=self.client.post('/api/events/storage/deposit-confirm/',{'reference_id':'DEPOT-X','bags_deposited':50},format='json')
        self.assertEqual(accepted.status_code,201)
        self.assertEqual(accepted.data['commission_fcfa'],1250)

    def test_transport_payment_verification_is_staff_only(self):
        self.client.force_authenticate(self.manager)
        denied=self.client.post('/api/events/transport/payment-verify/',{'reference_id':'PAY-X','amount_paid_fcfa':100000},format='json')
        self.assertEqual(denied.status_code,403)
        self.client.force_authenticate(self.staff)
        accepted=self.client.post('/api/events/transport/payment-verify/',{'reference_id':'PAY-X','amount_paid_fcfa':100000},format='json')
        self.assertEqual(accepted.status_code,201)
        self.assertEqual(accepted.data['commission_fcfa'],5000)
