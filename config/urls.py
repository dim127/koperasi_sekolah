from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from apps.accounts.views import home_view  # Import view home

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home_view, name='home'),  # Homepage
    path('accounts/', include('apps.accounts.urls')),
    path('products/', include('apps.products.urls')),
    path('transaction/', include('apps.transaction.urls')),
]

# Untuk development - serve media files
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
