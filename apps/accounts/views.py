from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.models import User
from django.db.models import Sum, Q, Count
from django.utils import timezone
from datetime import datetime, timedelta
from .models import UserProfile
from apps.transaction.models import Order, OrderItem, Payment  # ✅ IMPORT LENGKAP!



def user_login(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            
            # Redirect berdasarkan role
            if user.profile.role == 'admin':
                messages.success(request, f'✅ Selamat datang Admin {user.username}!')
                return redirect('accounts:admin_dashboard')
            else:
                messages.success(request, f'✅ Selamat datang {user.username}!')
                return redirect('products:list')
        else:
            messages.error(request, '❌ Username atau password salah!')
    
    return render(request, 'accounts/login.html')


def user_register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, '❌ Username sudah digunakan!')
        else:
            user = User.objects.create_user(username=username, password=password, email=email)
            messages.success(request, '✅ Registrasi berhasil! Silakan login.')
            return redirect('accounts:login')
    
    return render(request, 'accounts/register.html')


def user_logout(request):
    logout(request)
    messages.success(request, '✅ Logout berhasil!')
    return redirect('accounts:login')


# ============ ADMIN ONLY ============

@login_required
def admin_dashboard(request):
    """Dashboard khusus admin"""
    if request.user.profile.role != 'admin':
        messages.error(request, '❌ Anda tidak memiliki akses!')
        return redirect('products:list')
    
    # Statistik
    total_members = UserProfile.objects.filter(role='member').count()
    total_orders = Order.objects.count()
    total_revenue = Order.objects.filter(payment_status='paid').aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    total_debt = Order.objects.filter(payment_status__in=['unpaid', 'partial']).aggregate(Sum('debt_amount'))['debt_amount__sum'] or 0
    
    # Orders terbaru
    recent_orders = Order.objects.all()[:10]
    
    # Members dengan utang
    members_with_debt = UserProfile.objects.filter(role='member', total_debt__gt=0)
    
    context = {
        'total_members': total_members,
        'total_orders': total_orders,
        'total_revenue': total_revenue,
        'total_debt': total_debt,
        'recent_orders': recent_orders,
        'members_with_debt': members_with_debt,
    }
    return render(request, 'accounts/admin_dashboard.html', context)


@login_required
def member_list(request):
    """List semua anggota"""
    if request.user.profile.role != 'admin':
        messages.error(request, '❌ Anda tidak memiliki akses!')
        return redirect('products:list')
    
    members = UserProfile.objects.filter(role='member')
    context = {'members': members}
    return render(request, 'accounts/member_list.html', context)


@login_required
def member_create(request):
    """Admin buat akun anggota baru"""
    if request.user.profile.role != 'admin':
        messages.error(request, '❌ Anda tidak memiliki akses!')
        return redirect('products:list')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        member_id = request.POST.get('member_id')
        phone = request.POST.get('phone')
        address = request.POST.get('address')
        credit_limit = request.POST.get('credit_limit', 0)
        
        if User.objects.filter(username=username).exists():
            messages.error(request, '❌ Username sudah digunakan!')
        else:
            # Buat user
            user = User.objects.create_user(
                username=username,
                password=password,
                first_name=first_name,
                last_name=last_name
            )
            
            # Update profile
            user.profile.role = 'member'
            user.profile.member_id = member_id
            user.profile.phone = phone
            user.profile.address = address
            user.profile.credit_limit = credit_limit
            user.profile.save()
            
            messages.success(request, f'✅ Anggota {username} berhasil dibuat!')
            return redirect('accounts:member_list')
    
    return render(request, 'accounts/member_create.html')


@login_required
def member_edit(request, pk):
    """Edit data anggota"""
    if request.user.profile.role != 'admin':
        messages.error(request, '❌ Anda tidak memiliki akses!')
        return redirect('products:list')
    
    user = get_object_or_404(User, pk=pk)
    
    if request.method == 'POST':
        user.first_name = request.POST.get('first_name')
        user.last_name = request.POST.get('last_name')
        user.profile.member_id = request.POST.get('member_id')
        user.profile.phone = request.POST.get('phone')
        user.profile.address = request.POST.get('address')
        user.profile.credit_limit = request.POST.get('credit_limit', 0)
        user.save()
        user.profile.save()
        
        messages.success(request, f'✅ Data anggota {user.username} berhasil diupdate!')
        return redirect('accounts:member_list')
    
    context = {'member': user}
    return render(request, 'accounts/member_edit.html', context)


@login_required
def member_delete(request, pk):
    """Hapus anggota"""
    if request.user.profile.role != 'admin':
        messages.error(request, '❌ Anda tidak memiliki akses!')
        return redirect('products:list')
    
    user = get_object_or_404(User, pk=pk)
    username = user.username
    user.delete()
    
    messages.success(request, f'✅ Anggota {username} berhasil dihapus!')
    return redirect('accounts:member_list')

from datetime import datetime, timedelta
from django.utils import timezone
from django.db.models import Q, Count
from apps.transaction.models import Payment

@login_required
def financial_report(request):
    """Laporan Keuangan - HANYA ADMIN"""
    if request.user.profile.role != 'admin':
        messages.error(request, '❌ Anda tidak memiliki akses!')
        return redirect('products:list')
    
    # Ambil filter periode
    period = request.GET.get('period', 'today')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    # Set tanggal berdasarkan periode
    now = timezone.now()
    
    if period == 'today':
        start = now.replace(hour=0, minute=0, second=0)
        end = now.replace(hour=23, minute=59, second=59)
        label = 'Hari Ini'
    elif period == 'week':
        start = now - timedelta(days=7)
        end = now
        label = '7 Hari Terakhir'
    elif period == 'month':
        start = now - timedelta(days=30)
        end = now
        label = '30 Hari Terakhir'
    elif period == 'custom' and start_date and end_date:
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        label = f'{start_date} s/d {end_date}'
    else:
        start = now.replace(day=1, hour=0, minute=0, second=0)
        end = now
        label = 'Bulan Ini'
    
    # Query data
    orders = Order.objects.filter(created_at__range=[start, end])
    payments = Payment.objects.filter(payment_date__range=[start, end])
    
    # Statistik
    total_revenue = orders.filter(payment_status='paid').aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    total_orders = orders.count()
    total_debt = orders.filter(payment_status__in=['unpaid', 'partial']).aggregate(Sum('debt_amount'))['debt_amount__sum'] or 0
    total_payments = payments.aggregate(Sum('amount'))['amount__sum'] or 0
    
    # Transaksi per metode
    cash_orders = orders.filter(payment_method='cash').count()
    paylater_orders = orders.filter(payment_method='paylater').count()
    
    # Top 10 produk terlaris
    top_products = OrderItem.objects.filter(order__created_at__range=[start, end]) \
        .values('product__name') \
        .annotate(
            total_qty=Sum('quantity'),
            total_sales=Sum('subtotal')
        ).order_by('-total_qty')[:10]
    
    # Transaksi terbaru
    recent_orders = orders.order_by('-created_at')[:20]
    
    # Pembayaran cicilan terbaru
    recent_payments = payments.order_by('-payment_date')[:20]
    
    context = {
        'period': period,
        'period_label': label,
        'start_date': start,
        'end_date': end,
        'total_revenue': total_revenue,
        'total_orders': total_orders,
        'total_debt': total_debt,
        'total_payments': total_payments,
        'cash_orders': cash_orders,
        'paylater_orders': paylater_orders,
        'top_products': top_products,
        'recent_orders': recent_orders,
        'recent_payments': recent_payments,
    }
    return render(request, 'accounts/financial_report.html', context)

from django.http import HttpResponse
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

@login_required
def export_financial_excel(request):
    """Export Laporan Keuangan ke Excel - HANYA ADMIN"""
    if request.user.profile.role != 'admin':
        messages.error(request, '❌ Anda tidak memiliki akses!')
        return redirect('products:list')
    
    # ========== AMBIL PARAMETER FILTER ==========
    period = request.GET.get('period', 'today')
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    
    # ========== SET TANGGAL BERDASARKAN PERIODE ==========
    now = timezone.now()
    
    if period == 'today':
        start = now.replace(hour=0, minute=0, second=0)
        end = now.replace(hour=23, minute=59, second=59)
        label = 'Hari_Ini'
        period_text = 'HARI INI'
    elif period == 'week':
        start = now - timedelta(days=7)
        end = now
        label = '7_Hari_Terakhir'
        period_text = '7 HARI TERAKHIR'
    elif period == 'month':
        start = now - timedelta(days=30)
        end = now
        label = '30_Hari_Terakhir'
        period_text = '30 HARI TERAKHIR'
    elif period == 'custom' and start_date and end_date:
        start = datetime.strptime(start_date, '%Y-%m-%d')
        end = datetime.strptime(end_date, '%Y-%m-%d')
        label = f'{start_date}_sd_{end_date}'
        period_text = f'{start_date} s/d {end_date}'
    else:
        start = now.replace(day=1, hour=0, minute=0, second=0)
        end = now
        label = 'Bulan_Ini'
        period_text = 'BULAN INI'
    
    # ========== QUERY DATA ==========
    orders = Order.objects.filter(created_at__range=[start, end]).order_by('-created_at')
    
    # Statistik
    total_revenue = orders.filter(payment_status='paid').aggregate(Sum('total_amount'))['total_amount__sum'] or 0
    total_orders = orders.count()
    total_debt = orders.filter(payment_status__in=['unpaid', 'partial']).aggregate(Sum('debt_amount'))['debt_amount__sum'] or 0
    cash_orders = orders.filter(payment_method='cash').count()
    paylater_orders = orders.filter(payment_method='paylater').count()
    
    # ========== BUAT EXCEL WORKBOOK ==========
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Laporan Keuangan"
    
    # ========== STYLING ==========
    # Title Style
    title_font = Font(bold=True, size=16, color="1F4E78")
    subtitle_font = Font(bold=True, size=11, color="44546A")
    
    # Header Style
    header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    
    # Summary Style
    summary_fill = PatternFill(start_color="E7E6E6", end_color="E7E6E6", fill_type="solid")
    summary_font = Font(bold=True, size=10)
    
    # Border
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # ========== TITLE & HEADER ==========
    ws['A1'] = 'LAPORAN KEUANGAN KOPERASI DIGITAL'
    ws['A1'].font = title_font
    ws.merge_cells('A1:H1')
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')
    ws.row_dimensions[1].height = 25
    
    ws['A2'] = f'Periode: {period_text}'
    ws['A2'].font = subtitle_font
    ws.merge_cells('A2:H2')
    ws['A2'].alignment = Alignment(horizontal='center')
    
    ws['A3'] = f'Dicetak: {now.strftime("%d %B %Y, %H:%M")} WIB'
    ws['A3'].font = Font(size=9, color="7F7F7F")
    ws.merge_cells('A3:H3')
    ws['A3'].alignment = Alignment(horizontal='center')
    
    # ========== SUMMARY SECTION ==========
    row = 5
    ws[f'A{row}'] = 'RINGKASAN LAPORAN'
    ws[f'A{row}'].font = Font(bold=True, size=12, color="1F4E78")
    ws.merge_cells(f'A{row}:B{row}')
    
    row += 1
    summary_data = [
        ('Total Transaksi:', total_orders, ''),
        ('Total Pendapatan (Lunas):', total_revenue, 'currency'),
        ('Total Utang Tertunggak:', total_debt, 'currency'),
        ('Transaksi Tunai:', cash_orders, ''),
        ('Transaksi Paylater:', paylater_orders, ''),
    ]
    
    for label_text, value, format_type in summary_data:
        ws[f'A{row}'] = label_text
        ws[f'A{row}'].font = summary_font
        ws[f'A{row}'].fill = summary_fill
        ws[f'A{row}'].border = thin_border
        
        ws[f'B{row}'] = value
        ws[f'B{row}'].border = thin_border
        ws[f'B{row}'].alignment = Alignment(horizontal='right')
        
        if format_type == 'currency':
            ws[f'B{row}'].number_format = '"Rp "#,##0'
        
        row += 1
    
    # ========== TABLE HEADERS ==========
    row += 2
    headers = ['No', 'Tanggal', 'Order ID', 'Pembeli', 'Kelas', 'Total', 'Metode', 'Status']
    
    for col, header in enumerate(headers, start=1):
        cell = ws.cell(row=row, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = thin_border
    
    ws.row_dimensions[row].height = 20
    
    # ========== DATA TRANSAKSI ==========
    row += 1
    for idx, order in enumerate(orders, start=1):
        # No
        cell = ws.cell(row=row, column=1, value=idx)
        cell.border = thin_border
        cell.alignment = Alignment(horizontal='center')
        
        # Tanggal
        cell = ws.cell(row=row, column=2, value=order.created_at.strftime('%d/%m/%Y %H:%M'))
        cell.border = thin_border
        
        # Order ID
        cell = ws.cell(row=row, column=3, value=f'#{order.id}')
        cell.border = thin_border
        cell.alignment = Alignment(horizontal='center')
        
        # Pembeli
        cell = ws.cell(row=row, column=4, value=order.customer_name)
        cell.border = thin_border
        
        # Kelas
        cell = ws.cell(row=row, column=5, value=order.customer_class or '-')
        cell.border = thin_border
        cell.alignment = Alignment(horizontal='center')
        
        # Total
        cell = ws.cell(row=row, column=6, value=float(order.total_amount))
        cell.number_format = '"Rp "#,##0'
        cell.border = thin_border
        cell.alignment = Alignment(horizontal='right')
        
        # Metode
        cell = ws.cell(row=row, column=7, value='Tunai' if order.payment_method == 'cash' else 'Paylater')
        cell.border = thin_border
        cell.alignment = Alignment(horizontal='center')
        
        # Status
        status_text = 'Lunas' if order.payment_status == 'paid' else 'Utang'
        cell = ws.cell(row=row, column=8, value=status_text)
        cell.border = thin_border
        cell.alignment = Alignment(horizontal='center')
        
        # Color coding status
        if order.payment_status == 'paid':
            cell.fill = PatternFill(start_color="C6EFCE", end_color="C6EFCE", fill_type="solid")
            cell.font = Font(color="006100", bold=True)
        else:
            cell.fill = PatternFill(start_color="FFC7CE", end_color="FFC7CE", fill_type="solid")
            cell.font = Font(color="9C0006", bold=True)
        
        row += 1
    
    # ========== AUTO-ADJUST COLUMN WIDTH ==========
    column_widths = {
        'A': 8,   # No
        'B': 18,  # Tanggal
        'C': 12,  # Order ID
        'D': 25,  # Pembeli
        'E': 12,  # Kelas
        'F': 18,  # Total
        'G': 12,  # Metode
        'H': 12,  # Status
    }
    
    for col, width in column_widths.items():
        ws.column_dimensions[col].width = width
    
    # ========== FOOTER ==========
    row += 2
    ws[f'A{row}'] = f'Total: {total_orders} transaksi'
    ws[f'A{row}'].font = Font(bold=True, size=10)
    
    # ========== RESPONSE ==========
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename=Laporan_Keuangan_{label}.xlsx'
    
    wb.save(response)
    return response

from apps.products.models import Product

def home_view(request):
    """Homepage dengan data dinamis"""
    from .models import UserProfile
    
    total_members = UserProfile.objects.filter(role='member').count()
    total_products = Product.objects.filter(is_active=True).count()
    total_orders = Order.objects.count()
    featured_products = Product.objects.filter(is_active=True, stock__gt=0)[:4]
    
    context = {
        'total_members': total_members,
        'total_products': total_products,
        'total_orders': total_orders,
        'featured_products': featured_products,
    }
    return render(request, 'home.html', context)

