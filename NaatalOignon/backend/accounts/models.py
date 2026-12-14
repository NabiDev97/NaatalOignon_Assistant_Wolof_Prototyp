from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    class Role(models.TextChoices):
        PRODUCER='producer','Producteur'
        WHOLESALER='wholesaler','Grossiste'
        FIELD_AGENT='field_agent','Agent relais'
        STORAGE_MANAGER='storage_manager','Responsable stockage'
        CARRIER='carrier','Transporteur'
        ADMIN='admin','Administrateur'
    role=models.CharField(max_length=24,choices=Role.choices,default=Role.PRODUCER)
    phone_number=models.CharField(max_length=25,unique=True,null=True,blank=True)
    preferred_language=models.CharField(max_length=2,choices=[('fr','Français'),('wo','Wolof')],default='fr')
    def __str__(self):
        return self.get_full_name() or self.username

class SaleEvent(models.Model):
    """A sale confirmed by an authorized marketplace actor."""
    reference_id=models.CharField(max_length=100, unique=True)
    bags_sold=models.PositiveIntegerField()
    confirmed_by=models.ForeignKey('accounts.User',on_delete=models.PROTECT,related_name='confirmed_sales')
    confirmed_at=models.DateTimeField(auto_now_add=True)

class StorageDepositEvent(models.Model):
    """Physical deposit confirmation; a reservation is deliberately not enough."""
    reference_id=models.CharField(max_length=100, unique=True)
    bags_deposited=models.PositiveIntegerField()
    confirmed_by=models.ForeignKey('accounts.User',on_delete=models.PROTECT,related_name='confirmed_deposits')
    confirmed_at=models.DateTimeField(auto_now_add=True)

class TransportPaymentEvent(models.Model):
    """Successful transport payment recorded after provider/admin verification."""
    reference_id=models.CharField(max_length=100, unique=True)
    amount_paid_fcfa=models.PositiveBigIntegerField()
    verified_by=models.ForeignKey('accounts.User',on_delete=models.PROTECT,related_name='verified_transport_payments')
    verified_at=models.DateTimeField(auto_now_add=True)

class CommissionEntry(models.Model):
    """Immutable audit entry: one commission per service event/reference."""
    class Service(models.TextChoices):
        SALE='sale','Commercialisation'
        STORAGE='storage','Stockage'
        TRANSPORT='transport','Transport'
    class Status(models.TextChoices):
        PENDING='pending','À recouvrer'
        COLLECTED='collected','Encaissée'
        REVERSED='reversed','Contrepassée'
    service=models.CharField(max_length=16,choices=Service.choices)
    reference_id=models.CharField(max_length=100)
    quantity_bags=models.PositiveIntegerField(default=0)
    base_amount_fcfa=models.PositiveBigIntegerField(default=0)
    rate_value=models.PositiveIntegerField(help_text='FCFA/sac pour vente et stockage; pourcentage entier pour transport')
    amount_fcfa=models.PositiveBigIntegerField()
    status=models.CharField(max_length=16,choices=Status.choices,default=Status.PENDING)
    created_at=models.DateTimeField(auto_now_add=True)
    reversed_at=models.DateTimeField(null=True,blank=True)
    class Meta:
        ordering=['-created_at']
        constraints=[models.UniqueConstraint(fields=['service','reference_id'],name='uniq_commission_service_event')]
        indexes=[models.Index(fields=['service','status','created_at'], name='accounts_co_service_3f2d3a_idx')]
    def __str__(self):
        return f'{self.get_service_display()} · {self.reference_id} · {self.amount_fcfa} FCFA'
