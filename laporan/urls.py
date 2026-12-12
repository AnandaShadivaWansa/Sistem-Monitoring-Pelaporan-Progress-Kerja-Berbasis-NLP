from django.urls import path

from . import views
from .lampiran import unduh_lampiran

app_name = 'laporan'

urlpatterns = [
    path('baru/', views.buat_laporan, name='buat'),
    path('riwayat/', views.riwayat_laporan, name='riwayat'),
    path('<int:pk>/', views.detail_laporan, name='detail'),
    path('<int:pk>/feedback/', views.tambah_feedback, name='feedback'),
    path(
        '<int:pk>/item/<int:item_pk>/koreksi/',
        views.koreksi_kategori,
        name='koreksi',
    ),
    path(
        '<int:pk>/lampiran/<int:lampiran_pk>/',
        unduh_lampiran,
        name='lampiran_unduh',
    ),
]