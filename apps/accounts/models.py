from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('member', 'Member'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='member')
    
    # ✅ TAMBAHKAN INI (field baru):
    member_id = models.CharField(max_length=50, blank=True, null=True, unique=True)
    
    phone = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    credit_limit = models.DecimalField(max_digits=10, decimal_places=2, default=500000)
    total_debt = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.role}"


    
    @property
    def remaining_credit(self):
        """Sisa limit kredit yang tersedia"""
        return self.credit_limit - self.total_debt
    
    class Meta:
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'
        ordering = ['-created_at']

# Signal untuk auto-create profile
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Buat atau update UserProfile saat user di-save"""
    if created:
        # User baru dibuat - buat profile baru
        if instance.is_superuser or instance.is_staff:
            role = 'admin'
        else:
            role = 'member'
        UserProfile.objects.create(user=instance, role=role)
    else:
        # User di-update - pastikan profile ada dan save
        try:
            instance.profile.save()
        except UserProfile.DoesNotExist:
            # Jika profile belum ada (edge case), buat baru
            if instance.is_superuser or instance.is_staff:
                role = 'admin'
            else:
                role = 'member'
            UserProfile.objects.create(user=instance, role=role)
