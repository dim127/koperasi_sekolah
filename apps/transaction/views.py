from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum
from django.contrib.auth.models import User
from django.db import transaction as db_transaction
from decimal import Decimal  # ✅ IMPORT DECIMAL
from apps.products.models import Product
from .models import Order, OrderItem, Payment
import json
from django.db import transaction
from django.utils import timezone
from django.db.models import Q



@login_required
def cart_view(request):
    """Tampilan keranjang belanja (session-based)"""
    cart = request.session.get('cart', {})
    cart_items = []
    total = 0
    
    for product_id, item in cart.items():
        try:
            product = Product.objects.get(id=product_id)
            subtotal = product.price * item['quantity']
            cart_items.append({
                'product': product,
                'quantity': item['quantity'],
                'subtotal': subtotal
            })
            total += subtotal
        except Product.DoesNotExist:
            continue
    
    context = {
        'cart_items': cart_items,
        'total': total
    }
    return render(request, 'transaction/cart.html', context)


@login_required
def add_to_cart(request, pk):
    """Tambah produk ke keranjang"""
    product = get_object_or_404(Product, pk=pk)
    
    if product.stock < 1:
        messages.error(request, f'❌ {product.name} stok habis!')
        return redirect('products:detail', pk=pk)
    
    cart = request.session.get('cart', {})
    product_id = str(pk)
    
    if product_id in cart:
        cart[product_id]['quantity'] += 1
    else:
        cart[product_id] = {
            'quantity': 1,
            'name': product.name,
            'price': float(product.price)
        }
    
    request.session['cart'] = cart
    messages.success(request, f'✅ {product.name} ditambahkan ke keranjang!')
    return redirect('transaction:cart')


@login_required
def update_cart(request, pk):
    """Update jumlah item di keranjang"""
    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        cart = request.session.get('cart', {})
        product_id = str(pk)
        
        if quantity > 0:
            cart[product_id]['quantity'] = quantity
        else:
            del cart[product_id]
        
        request.session['cart'] = cart
        messages.success(request, '✅ Keranjang diupdate!')
    
    return redirect('transaction:cart')


@login_required
def remove_from_cart(request, pk):
    """Hapus item dari keranjang"""
    cart = request.session.get('cart', {})
    product_id = str(pk)
    
    if product_id in cart:
        del cart[product_id]
        request.session['cart'] = cart
        messages.success(request, '✅ Produk dihapus dari keranjang!')
    
    return redirect('transaction:cart')


@login_required
def checkout(request):
    """Proses checkout dengan opsi Tunai atau Paylater"""
    cart = request.session.get('cart', {})
    
    if not cart:
        messages.warning(request, '⚠️ Keranjang Anda kosong!')
        return redirect('products:list')
    
    if request.method == 'POST':
        customer_name = request.POST.get('customer_name')
        customer_class = request.POST.get('customer_class', '')
        payment_method = request.POST.get('payment_method', 'cash')
        notes = request.POST.get('notes', '')
        
        # Hitung total
        total = 0
        cart_items = []
        
        for product_id, item in cart.items():
            try:
                product = Product.objects.get(id=product_id)
                quantity = item['quantity']
                
                # Cek stok
                if product.stock < quantity:
                    messages.error(request, f'❌ Stok {product.name} tidak cukup! (Tersedia: {product.stock})')
                    return redirect('transaction:cart')
                
                subtotal = product.price * quantity
                cart_items.append({
                    'product': product,
                    'quantity': quantity,
                    'price': product.price,
                    'subtotal': subtotal
                })
                total += subtotal
            except Product.DoesNotExist:
                continue
        
        # CEK PAYLATER
        if payment_method == 'paylater':
            user_profile = request.user.profile
            
            if user_profile.remaining_credit < total:
                messages.error(request, f'❌ Limit kredit tidak cukup! (Sisa: Rp {user_profile.remaining_credit})')
                return redirect('transaction:cart')
            
            order = Order.objects.create(
                user=request.user,
                customer_name=customer_name,
                customer_class=customer_class,
                total_amount=total,
                payment_method='paylater',
                payment_status='unpaid',
                paid_amount=0,
                debt_amount=total,
                status='completed',
                notes=notes
            )
            
            user_profile.total_debt += total
            user_profile.save()
        else:
            order = Order.objects.create(
                user=request.user,
                customer_name=customer_name,
                customer_class=customer_class,
                total_amount=total,
                payment_method='cash',
                payment_status='paid',
                paid_amount=total,
                debt_amount=0,
                status='completed',
                notes=notes
            )
        
        # Buat order items & kurangi stok
        for item in cart_items:
            OrderItem.objects.create(
                order=order,
                product=item['product'],
                quantity=item['quantity'],
                price=item['price'],
                subtotal=item['subtotal']
            )
            
            item['product'].stock -= item['quantity']
            item['product'].save()
        
        # Kosongkan keranjang
        request.session['cart'] = {}
        
        messages.success(request, f'✅ Transaksi berhasil! Order #{order.id}')
        return redirect('transaction:invoice', pk=order.id)
    
    # Hitung cart untuk tampilan checkout
    cart_items = []
    total = 0
    
    for product_id, item in cart.items():
        try:
            product = Product.objects.get(id=product_id)
            subtotal = product.price * item['quantity']
            cart_items.append({
                'product': product,
                'quantity': item['quantity'],
                'subtotal': subtotal
            })
            total += subtotal
        except Product.DoesNotExist:
            continue
    
    # Cek limit kredit user
    user_profile = request.user.profile
    can_paylater = user_profile.remaining_credit >= total
    
    context = {
        'cart_items': cart_items,
        'total': total,
        'can_paylater': can_paylater,
        'remaining_credit': user_profile.remaining_credit,
    }
    return render(request, 'transaction/checkout.html', context)


@login_required
def order_history(request):
    """Riwayat transaksi"""
    orders = Order.objects.filter(user=request.user)
    
    total_orders = orders.count()
    total_spent = orders.filter(status='completed').aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    
    context = {
        'orders': orders,
        'total_orders': total_orders,
        'total_spent': total_spent
    }
    return render(request, 'transaction/history.html', context)


@login_required
def invoice_view(request, pk):
    """Struk/Invoice digital"""
    order = get_object_or_404(Order, pk=pk, user=request.user)
    context = {'order': order}
    return render(request, 'transaction/invoice.html', context)


# ============ DEBT MANAGEMENT ============

@login_required
def debt_list(request):
    """Daftar utang anggota - HANYA ADMIN"""
    if request.user.profile.role != 'admin':
        messages.error(request, '❌ Anda tidak memiliki akses!')
        return redirect('products:list')
    
    # ✅ QUERY BENAR: debt_amount__gt=0 PASTI ADA
    unpaid_orders = Order.objects.filter(
        Q(payment_status__in=['unpaid', 'partial']) & Q(debt_amount__gt=0)
    ).select_related('user')
    
    debt_summary = {}
    for order in unpaid_orders:
        user = order.user
        if user not in debt_summary:
            debt_summary[user] = {
                'total_debt': 0,
                'orders': []
            }
        debt_summary[user]['total_debt'] += order.debt_amount
        debt_summary[user]['orders'].append(order)
    
    context = {'debt_summary': debt_summary}
    return render(request, 'transaction/debt_list.html', context)




@login_required
def debt_detail(request, user_id):
    """Detail utang per anggota - HANYA ADMIN"""
    if request.user.profile.role != 'admin':
        messages.error(request, '❌ Anda tidak memiliki akses!')
        return redirect('transaction:history')
    
    user = get_object_or_404(User, pk=user_id)
    orders = Order.objects.filter(user=user, payment_status__in=['unpaid', 'partial'])
    
    total_debt = orders.aggregate(Sum('debt_amount'))['debt_amount__sum'] or 0
    
    context = {
        'member': user,
        'orders': orders,
        'total_debt': total_debt
    }
    return render(request, 'transaction/debt_detail.html', context)


@login_required
def payment_create(request, order_id):
    """Form pembayaran cicilan - HANYA ADMIN"""
    if request.user.profile.role != 'admin':
        messages.error(request, '❌ Anda tidak memiliki akses!')
        return redirect('transaction:history')
    
    order = get_object_or_404(Order, pk=order_id)
    
    if request.method == 'POST':
        amount = Decimal(request.POST.get('amount', 0))  # ✅ CONVERT KE DECIMAL
        notes = request.POST.get('notes', '')
        
        if amount <= 0:
            messages.error(request, '❌ Jumlah pembayaran harus lebih dari 0!')
            return redirect('transaction:payment_create', order_id=order_id)
        
        if amount > order.debt_amount:
            messages.error(request, f'❌ Jumlah pembayaran tidak boleh lebih dari sisa utang (Rp {order.debt_amount:,.0f})!')
            return redirect('transaction:payment_create', order_id=order_id)
        
        # Gunakan transaction untuk memastikan konsistensi data
        with db_transaction.atomic():
            # Buat record payment
            Payment.objects.create(
                order=order,
                amount=amount,
                notes=notes,
                recorded_by=request.user
            )
            
            # Update order
            order.paid_amount += amount
            order.debt_amount -= amount
            
            # Cek apakah lunas
            if order.debt_amount <= 0:
                order.payment_status = 'paid'
                order.debt_amount = 0
                messages.success(request, f'🎉 LUNAS! Order #{order.id} telah lunas!')
            else:
                order.payment_status = 'partial'
                messages.success(request, f'✅ Pembayaran Rp {amount:,.0f} berhasil dicatat!')
            
            order.save()
            
            # Update total debt user
            user_profile = order.user.profile
            user_profile.total_debt = Order.objects.filter(
                user=order.user,
                payment_status__in=['unpaid', 'partial']
            ).aggregate(Sum('debt_amount'))['debt_amount__sum'] or 0
            user_profile.save()
        
        return redirect('transaction:debt_detail', user_id=order.user.id)
    
    context = {'order': order}
    return render(request, 'transaction/payment_create.html', context)


@login_required
def my_debt(request):
    """Halaman utang sendiri - ANGGOTA"""
    orders = Order.objects.filter(user=request.user, payment_status__in=['unpaid', 'partial'])
    total_debt = orders.aggregate(Sum('debt_amount'))['debt_amount__sum'] or 0
    
    # Ambil semua pembayaran
    all_payments = Payment.objects.filter(order__user=request.user).order_by('-payment_date')[:10]
    
    context = {
        'orders': orders,
        'total_debt': total_debt,
        'payments': all_payments
    }
    return render(request, 'transaction/my_debt.html', context)

# ============ KELOLA UTANG AKUMULATIF (TAMBAHAN BARU) ============

@login_required
def manage_utang(request):
    """Kelola Utang - Admin bisa bayarkan utang member secara AKUMULATIF"""
    if request.user.profile.role != 'admin':
        messages.error(request, '❌ Anda tidak memiliki akses!')
        return redirect('products:list')
    
    members_with_debt = User.objects.filter(
        profile__total_debt__gt=0,
        profile__role='member'
    ).order_by('-profile__total_debt')
    
    context = {'members': members_with_debt}
    return render(request, 'transaction/manage_utang.html', context)


@login_required
def bayar_utang_akumulatif(request, user_id):
    """Bayar utang member AKUMULATIF"""
    if request.user.profile.role != 'admin':
        messages.error(request, '❌ Anda tidak memiliki akses!')
        return redirect('products:list')
    
    member = get_object_or_404(User, pk=user_id)
    
    if request.method == 'POST':
        jumlah_bayar = Decimal(request.POST.get('jumlah_bayar', 0))
        catatan = request.POST.get('catatan', '')
        
        if jumlah_bayar <= 0:
            messages.error(request, '❌ Jumlah pembayaran harus lebih dari 0!')
            return redirect('transaction:debt_list')
        
        if jumlah_bayar > member.profile.total_debt:
            messages.error(request, f'❌ Maksimal Rp {member.profile.total_debt:,.0f}!')
            return redirect('transaction:debt_list')
        
        with db_transaction.atomic():
            # UPDATE PROFILE MEMBER ✅
            member.profile.total_debt -= jumlah_bayar
            member.profile.total_paid += jumlah_bayar
            member.profile.save()
            
            # UPDATE SEMUA ORDER YANG UNPAID/PARTIAL ✅
            unpaid_orders = Order.objects.filter(
                user=member,
                payment_status__in=['unpaid', 'partial'],
                debt_amount__gt=0
            ).order_by('created_at')
            
            sisa_bayar = jumlah_bayar
            
            for order in unpaid_orders:
                if sisa_bayar <= 0:
                    break
                
                if order.debt_amount > 0:
                    if sisa_bayar >= order.debt_amount:
                        sisa_bayar -= order.debt_amount
                        order.paid_amount += order.debt_amount
                        order.debt_amount = 0
                        order.payment_status = 'paid'
                    else:
                        order.paid_amount += sisa_bayar
                        order.debt_amount -= sisa_bayar
                        order.payment_status = 'partial'
                        sisa_bayar = 0
                    
                    order.save()
            
            # CATAT PEMBAYARAN
            Payment.objects.create(
                order=None,
                amount=jumlah_bayar,
                payment_date=timezone.now(),
                notes=f'Pembayaran akumulatif: {catatan}',
                recorded_by=request.user
            )
            
            messages.success(
                request,
                f'✅ Pembayaran Rp {jumlah_bayar:,.0f} berhasil!\n'
                f'Sisa hutang: Rp {member.profile.total_debt:,.0f}'
            )
            return redirect('transaction:debt_list')
    
    context = {'member': member}
    return render(request, 'transaction/debt_list.html', context)




