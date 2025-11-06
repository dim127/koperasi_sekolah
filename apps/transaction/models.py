from django.db import models
from django.contrib.auth.models import User
from apps.products.models import Product


class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Selesai'),
        ('cancelled', 'Dibatalkan'),
    ]
    
    PAYMENT_METHOD = [
        ('cash', 'Tunai'),
        ('paylater', 'Utang/Paylater'),  # ← BARU!
    ]
    
    PAYMENT_STATUS = [  # ← BARU!
        ('paid', 'Lunas'),
        ('unpaid', 'Belum Lunas'),
        ('partial', 'Dibayar Sebagian'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='orders')
    customer_name = models.CharField(max_length=200)
    customer_class = models.CharField(max_length=50, blank=True, null=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD, default='cash')
    payment_status = models.CharField(max_length=20, choices=PAYMENT_STATUS, default='paid')  # ← BARU!
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)  # ← BARU!
    debt_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)  # ← BARU!
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    notes = models.TextField(blank=True, null=True)
    approved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_orders')  # ← BARU!
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Order #{self.id} - {self.customer_name} - Rp {self.total_amount}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    
    def __str__(self):
        return f"{self.product.name} x{self.quantity}"
    
    def save(self, *args, **kwargs):
        self.subtotal = self.price * self.quantity
        super().save(*args, **kwargs)


class Payment(models.Model):  # ← MODEL BARU untuk cicilan
    order = models.ForeignKey(
        Order, 
        on_delete=models.CASCADE, 
        related_name='payments',
        null=True,      # ← TAMBAHKAN INI
        blank=True      # ← TAMBAHKAN INI
    )
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    payment_date = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True, null=True)
    recorded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    def __str__(self):
        if self.order:
            return f"Payment Rp {self.amount} for Order #{self.order.id}"
        else:
            return f"Payment Rp {self.amount} - Akumulatif"

