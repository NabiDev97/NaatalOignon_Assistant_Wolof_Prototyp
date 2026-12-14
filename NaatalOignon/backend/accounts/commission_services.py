from django.db import IntegrityError, transaction
from django.utils import timezone
from .models import CommissionEntry

SALE_FCFA_PER_BAG = 200
STORAGE_FCFA_PER_BAG = 25
TRANSPORT_PERCENT = 5

@transaction.atomic
def _create_once(*, service, reference_id, quantity_bags=0, base_amount_fcfa=0, rate_value, amount_fcfa):
    if not reference_id or len(str(reference_id)) > 100:
        raise ValueError('Une référence d’opération valide est obligatoire.')
    if amount_fcfa <= 0:
        raise ValueError('Le montant de commission doit être positif.')
    try:
        # Inner savepoint lets us recover cleanly from a concurrent duplicate insert.
        with transaction.atomic():
            entry = CommissionEntry.objects.create(
                service=service, reference_id=str(reference_id), quantity_bags=quantity_bags,
                base_amount_fcfa=base_amount_fcfa, rate_value=rate_value, amount_fcfa=amount_fcfa,
            )
        return entry, True
    except IntegrityError:
        # Idempotence: same event cannot be charged twice for the same service.
        existing = CommissionEntry.objects.get(service=service, reference_id=str(reference_id))
        if (existing.quantity_bags != quantity_bags or existing.base_amount_fcfa != base_amount_fcfa
                or existing.amount_fcfa != amount_fcfa):
            raise ValueError('Cette référence existe déjà avec des données différentes.')
        return existing, False

@transaction.atomic
def record_sale_commission(*, sale_id, bags_sold):
    if bags_sold <= 0: raise ValueError('Le nombre de sacs vendus doit être positif.')
    return _create_once(service=CommissionEntry.Service.SALE, reference_id=sale_id,
        quantity_bags=bags_sold, rate_value=SALE_FCFA_PER_BAG,
        amount_fcfa=bags_sold * SALE_FCFA_PER_BAG)

@transaction.atomic
def record_storage_commission(*, deposit_id, bags_deposited):
    if bags_deposited <= 0: raise ValueError('Le nombre de sacs déposés doit être positif.')
    return _create_once(service=CommissionEntry.Service.STORAGE, reference_id=deposit_id,
        quantity_bags=bags_deposited, rate_value=STORAGE_FCFA_PER_BAG,
        amount_fcfa=bags_deposited * STORAGE_FCFA_PER_BAG)

@transaction.atomic
def record_transport_commission(*, payment_id, amount_paid_fcfa):
    if amount_paid_fcfa <= 0: raise ValueError('Le montant payé doit être positif.')
    commission = (amount_paid_fcfa * TRANSPORT_PERCENT) // 100
    if commission <= 0: raise ValueError('Montant payé trop faible pour calculer la commission.')
    return _create_once(service=CommissionEntry.Service.TRANSPORT, reference_id=payment_id,
        base_amount_fcfa=amount_paid_fcfa, rate_value=TRANSPORT_PERCENT,
        amount_fcfa=commission)

@transaction.atomic
def reverse_commission(*, service, reference_id):
    entry = CommissionEntry.objects.select_for_update().get(service=service, reference_id=reference_id)
    if entry.status != CommissionEntry.Status.REVERSED:
        entry.status = CommissionEntry.Status.REVERSED
        entry.reversed_at = timezone.now()
        entry.save(update_fields=['status', 'reversed_at'])
    return entry
