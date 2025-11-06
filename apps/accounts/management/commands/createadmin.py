from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from apps.accounts.models import UserProfile
from django.db.models.signals import post_save

class Command(BaseCommand):
    help = 'Create admin user with full access (bypassing signals)'

    def add_arguments(self, parser):
        parser.add_argument('username', type=str, help='Username for admin')
        parser.add_argument('password', type=str, help='Password for admin')
        parser.add_argument('--firstname', type=str, default='Admin', help='First name')
        parser.add_argument('--lastname', type=str, default='Koperasi', help='Last name')
        parser.add_argument('--phone', type=str, default='081234567890', help='Phone number')

    def handle(self, *args, **kwargs):
        username = kwargs['username']
        password = kwargs['password']
        firstname = kwargs['firstname']
        lastname = kwargs['lastname']
        phone = kwargs['phone']
        
        # Cek user sudah ada
        if User.objects.filter(username=username).exists():
            self.stdout.write(self.style.ERROR(f'❌ User {username} sudah ada!'))
            return
        
        # Matikan signal sementara untuk bypass auto-create profile
        from apps.accounts.models import create_user_profile
        post_save.disconnect(create_user_profile, sender=User)
        
        # Buat user
        user = User.objects.create_user(
            username=username,
            password=password,
            first_name=firstname,
            last_name=lastname,
            is_staff=True,
            is_superuser=True
        )
        
        # Nyalakan signal lagi
        post_save.connect(create_user_profile, sender=User)
        
        # Buat profile dengan role admin
        UserProfile.objects.create(
            user=user,
            role='admin',
            phone=phone
        )
        
        self.stdout.write(self.style.SUCCESS('=' * 50))
        self.stdout.write(self.style.SUCCESS('✅ ADMIN BERHASIL DIBUAT!'))
        self.stdout.write(self.style.SUCCESS('=' * 50))
        self.stdout.write(self.style.SUCCESS(f'Username: {username}'))
        self.stdout.write(self.style.SUCCESS(f'Password: {password}'))
        self.stdout.write(self.style.SUCCESS(f'Role: admin'))
        self.stdout.write(self.style.SUCCESS(f'Full Access: ✅'))
        self.stdout.write(self.style.SUCCESS('=' * 50))
