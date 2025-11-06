from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator

class Product(models.Model):
    CATEGORY_CHOICES = [
        ('rumah_tangga', 'Produk Rumah Tangga'),
        ('perawatan_diri', 'Produk Perawatan Diri'),
        ('kebersihan', 'Produk Kebersihan'),
        ('lainnya', 'Lainnya')
    ]
    
    name = models.CharField(max_length=200, verbose_name='Nama Produk')
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, verbose_name='Kategori')
    description = models.TextField(verbose_name='Deskripsi')
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], verbose_name='Harga')
    stock = models.IntegerField(validators=[MinValueValidator(0)], verbose_name='Stok')
    image = models.ImageField(upload_to='products/', blank=True, null=True, verbose_name='Gambar')
    is_active = models.BooleanField(default=True, verbose_name='Aktif')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Produk'
        verbose_name_plural = 'Produk'
    
    def __str__(self):
        return self.name
