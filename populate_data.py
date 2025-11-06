import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from apps.products.models import Product

products = [
    {"name": "Pensil 2B", "category": "stationery", "description": "Pensil 2B berkualitas tinggi untuk menulis dan menggambar", "price": 3000, "stock": 50},
    {"name": "Buku Tulis 38 Lembar", "category": "stationery", "description": "Buku tulis bergaris 38 lembar", "price": 5000, "stock": 100},
    {"name": "Penggaris 30cm", "category": "stationery", "description": "Penggaris plastik transparan 30cm", "price": 2500, "stock": 75},
    {"name": "Pulpen Biru", "category": "stationery", "description": "Pulpen tinta biru smooth", "price": 2000, "stock": 120},
    {"name": "Snack Chitato", "category": "snack", "description": "Keripik kentang rasa sapi panggang 68g", "price": 10000, "stock": 30},
    {"name": "Aqua 600ml", "category": "snack", "description": "Air mineral dalam kemasan 600ml", "price": 3500, "stock": 80},
    {"name": "Buku Paket Matematika", "category": "book", "description": "Buku paket Matematika kelas 10 SMA", "price": 75000, "stock": 8},
    {"name": "Seragam Putih Merah", "category": "uniform", "description": "Seragam putih merah ukuran L", "price": 150000, "stock": 5},
]

print("Creating products...")
for p in products:
    product = Product.objects.create(**p)
    print(f"✅ Created: {product.name}")

print(f"\n🎉 Total {Product.objects.count()} products created successfully!")
