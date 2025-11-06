from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.http import JsonResponse
from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Product
from .serializers import ProductSerializer

def product_list(request):
    """List produk dengan ADVANCED SEARCH & FILTER"""
    products = Product.objects.filter(is_active=True)
    
    # ✅ ADVANCED SEARCH
    query = request.GET.get('q', '').strip()
    search_mode = request.GET.get('mode', 'contains')  # contains, exact, startswith
    
    if query:
        if search_mode == 'exact':
            # Exact match - harus sama persis
            products = products.filter(
                Q(name__iexact=query) |
                Q(description__icontains=query)
            )
        elif search_mode == 'startswith':
            # Starts with - dimulai dengan keyword
            products = products.filter(
                Q(name__istartswith=query) |
                Q(description__icontains=query)
            )
        else:  # contains (default)
            # Contains - mengandung keyword (paling flexible)
            # Split query jadi multiple keywords
            keywords = query.split()
            
            # Search untuk setiap keyword
            query_filter = Q()
            for keyword in keywords:
                query_filter |= (
                    Q(name__icontains=keyword) |
                    Q(description__icontains=keyword)
                )
            
            products = products.filter(query_filter)
    
    # ✅ CATEGORY FILTER
    category = request.GET.get('category', '').strip()
    if category:
        products = products.filter(category=category)
    
    # ✅ PRICE RANGE FILTER
    min_price = request.GET.get('min_price', '').strip()
    max_price = request.GET.get('max_price', '').strip()
    
    if min_price:
        try:
            products = products.filter(price__gte=float(min_price))
        except ValueError:
            pass
    
    if max_price:
        try:
            products = products.filter(price__lte=float(max_price))
        except ValueError:
            pass
    
    # ✅ STOCK FILTER
    stock_filter = request.GET.get('stock', '').strip()
    if stock_filter == 'available':
        products = products.filter(stock__gt=0)
    elif stock_filter == 'low':
        products = products.filter(stock__gt=0, stock__lte=10)
    elif stock_filter == 'out':
        products = products.filter(stock=0)
    
    # ✅ SORTING
    sort_by = request.GET.get('sort', 'name')
    if sort_by == 'price_low':
        products = products.order_by('price')
    elif sort_by == 'price_high':
        products = products.order_by('-price')
    elif sort_by == 'stock_low':
        products = products.order_by('stock')
    elif sort_by == 'stock_high':
        products = products.order_by('-stock')
    elif sort_by == 'newest':
        products = products.order_by('-created_at')
    else:  # name (default)
        products = products.order_by('name')
    
    # ✅ AJAX REQUEST - Return JSON untuk autocomplete
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        products_data = []
        for product in products[:10]:
            products_data.append({
                'id': product.pk,
                'name': product.name,
                'price': f"{product.price:,.0f}",
                'stock': product.stock,
                'category_display': product.get_category_display(),
                'image': product.image.url if product.image else None,
            })
        return JsonResponse({'products': products_data})
    
    context = {
        'products': products,
        'categories': Product.CATEGORY_CHOICES,
        'search_query': query,
        'search_mode': search_mode,
        'selected_category': category,
        'min_price': min_price,
        'max_price': max_price,
        'stock_filter': stock_filter,
        'sort_by': sort_by,
    }
    
    return render(request, 'products/list.html', context)


def product_detail(request, pk):
    """Detail produk"""
    product = get_object_or_404(Product, pk=pk, is_active=True)
    
    related_products = Product.objects.filter(
        category=product.category,
        is_active=True
    ).exclude(pk=pk).order_by('name')[:4]
    
    context = {
        'product': product,
        'related_products': related_products,
    }
    
    return render(request, 'products/detail.html', context)


@login_required
def product_create(request):
    """Tambah produk - ADMIN ONLY"""
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'admin':
        messages.error(request, '❌ Anda tidak memiliki akses!')
        return redirect('products:list')
    
    if request.method == 'POST':
        try:
            name = request.POST.get('name')
            category = request.POST.get('category')
            price = request.POST.get('price')
            stock = request.POST.get('stock')
            description = request.POST.get('description', '')
            image = request.FILES.get('image')
            
            if not all([name, category, price, stock]):
                messages.error(request, '❌ Semua field wajib diisi!')
                return render(request, 'products/create.html', {
                    'categories': Product.CATEGORY_CHOICES
                })
            
            product = Product.objects.create(
                name=name,
                category=category,
                price=price,
                stock=stock,
                description=description,
                image=image,
                is_active=True
            )
            
            messages.success(request, f'✅ Produk "{name}" berhasil ditambahkan!')
            return redirect('products:detail', pk=product.pk)
            
        except Exception as e:
            messages.error(request, f'❌ Error: {str(e)}')
    
    context = {'categories': Product.CATEGORY_CHOICES}
    return render(request, 'products/create.html', context)


@login_required
def product_edit(request, pk):
    """Edit produk - ADMIN ONLY"""
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'admin':
        messages.error(request, '❌ Anda tidak memiliki akses!')
        return redirect('products:detail', pk=pk)
    
    product = get_object_or_404(Product, pk=pk)
    
    if request.method == 'POST':
        try:
            product.name = request.POST.get('name')
            product.category = request.POST.get('category')
            product.price = request.POST.get('price')
            product.stock = request.POST.get('stock')
            product.description = request.POST.get('description', '')
            
            if request.FILES.get('image'):
                product.image = request.FILES.get('image')
            
            product.save()
            
            messages.success(request, f'✅ Produk "{product.name}" berhasil diupdate!')
            return redirect('products:detail', pk=product.pk)
            
        except Exception as e:
            messages.error(request, f'❌ Error: {str(e)}')
    
    context = {
        'product': product,
        'categories': Product.CATEGORY_CHOICES
    }
    return render(request, 'products/edit.html', context)


@login_required
def product_delete(request, pk):
    """Hapus produk - ADMIN ONLY"""
    if not hasattr(request.user, 'profile') or request.user.profile.role != 'admin':
        messages.error(request, '❌ Anda tidak memiliki akses!')
        return redirect('products:detail', pk=pk)
    
    product = get_object_or_404(Product, pk=pk)
    product_name = product.name
    
    if request.method == 'POST':
        product.is_active = False
        product.save()
        
        messages.success(request, f'✅ Produk "{product_name}" berhasil dihapus!')
        return redirect('products:list')
    
    context = {'product': product}
    return render(request, 'products/delete_confirm.html', context)


# REST API
class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.filter(is_active=True)
    serializer_class = ProductSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        query = self.request.query_params.get('q', None)
        if query:
            queryset = queryset.filter(
                Q(name__icontains=query) |
                Q(description__icontains=query)
            )
        
        category = self.request.query_params.get('category', None)
        if category:
            queryset = queryset.filter(category=category)
        
        return queryset.order_by('name')
