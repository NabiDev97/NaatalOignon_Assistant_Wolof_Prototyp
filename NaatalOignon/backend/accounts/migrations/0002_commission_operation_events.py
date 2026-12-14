from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies=[('accounts','0001_initial')]
    operations=[
        migrations.CreateModel(name='SaleEvent',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('reference_id',models.CharField(max_length=100,unique=True)),
            ('bags_sold',models.PositiveIntegerField()),
            ('confirmed_at',models.DateTimeField(auto_now_add=True)),
            ('confirmed_by',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='confirmed_sales',to='accounts.user')),
        ]),
        migrations.CreateModel(name='StorageDepositEvent',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('reference_id',models.CharField(max_length=100,unique=True)),
            ('bags_deposited',models.PositiveIntegerField()),
            ('confirmed_at',models.DateTimeField(auto_now_add=True)),
            ('confirmed_by',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='confirmed_deposits',to='accounts.user')),
        ]),
        migrations.CreateModel(name='TransportPaymentEvent',fields=[
            ('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),
            ('reference_id',models.CharField(max_length=100,unique=True)),
            ('amount_paid_fcfa',models.PositiveBigIntegerField()),
            ('verified_at',models.DateTimeField(auto_now_add=True)),
            ('verified_by',models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,related_name='verified_transport_payments',to='accounts.user')),
        ]),
    ]
