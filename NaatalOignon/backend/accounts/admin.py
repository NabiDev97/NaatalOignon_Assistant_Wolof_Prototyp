from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, CommissionEntry, SaleEvent, StorageDepositEvent, TransportPaymentEvent

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (('Profil NaatalOignon', {'fields': ('role','phone_number','preferred_language')}),)
    add_fieldsets = UserAdmin.add_fieldsets + (('Profil NaatalOignon', {'fields': ('role','phone_number','preferred_language')}),)

@admin.register(CommissionEntry)
class CommissionEntryAdmin(admin.ModelAdmin):
    list_display = ('service','reference_id','quantity_bags','base_amount_fcfa','amount_fcfa','status','created_at')
    list_filter = ('service','status','created_at')
    search_fields = ('reference_id',)
    def has_add_permission(self, request): return False
    def has_delete_permission(self, request, obj=None): return False
    readonly_fields = ('service','reference_id','quantity_bags','base_amount_fcfa','rate_value','amount_fcfa','created_at','reversed_at')

@admin.register(SaleEvent)
class SaleEventAdmin(admin.ModelAdmin):
    list_display=('reference_id','bags_sold','confirmed_by','confirmed_at')
    readonly_fields=('reference_id','bags_sold','confirmed_by','confirmed_at')
    def has_add_permission(self, request): return False
    def has_delete_permission(self, request, obj=None): return False

@admin.register(StorageDepositEvent)
class StorageDepositEventAdmin(admin.ModelAdmin):
    list_display=('reference_id','bags_deposited','confirmed_by','confirmed_at')
    readonly_fields=('reference_id','bags_deposited','confirmed_by','confirmed_at')
    def has_add_permission(self, request): return False
    def has_delete_permission(self, request, obj=None): return False

@admin.register(TransportPaymentEvent)
class TransportPaymentEventAdmin(admin.ModelAdmin):
    list_display=('reference_id','amount_paid_fcfa','verified_by','verified_at')
    readonly_fields=('reference_id','amount_paid_fcfa','verified_by','verified_at')
    def has_add_permission(self, request): return False
    def has_delete_permission(self, request, obj=None): return False
