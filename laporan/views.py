import datetime

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.views import role_required

from .analisis import analisis_laporan, kelompokkan, perbarui_ringkasan
from .forms import LaporanMingguanForm
from .lampiran import simpan_lampiran
from .models import Feedback, ItemKlasifikasi, KegiatanHarian, Laporan


@role_required('personel')
def buat_laporan(request):
    if request.method == 'POST':
        form = LaporanMingguanForm(request.POST, request.FILES, personel=request.user)
        if form.is_valid():
            with transaction.atomic():
                laporan = Laporan.objects.create(
                    personel=request.user,
                    periode_minggu=form.cleaned_data['periode_minggu'],
                )
                KegiatanHarian.objects.bulk_create([
                    KegiatanHarian(laporan=laporan, **data)
                    for data in form.data_kegiatan()
                ])
                if form.cleaned_data.get('lampiran'):
                    simpan_lampiran(laporan, form.cleaned_data['lampiran'])
            # Analisis dijalankan setelah laporan tersimpan; kegagalan analisis
            # tidak membatalkan laporan (status_analisis menjadi 'gagal').
            analisis_laporan(laporan)
            messages.success(request, 'Laporan berhasil disimpan.')
            return redirect('laporan:detail', pk=laporan.pk)
    else:
        form = LaporanMingguanForm(personel=request.user)
    return render(request, 'laporan/form_laporan.html', {'form': form})


@login_required
def detail_laporan(request, pk):
    laporan = get_object_or_404(Laporan, pk=pk)
    if request.user.role != 'spv' and laporan.personel != request.user:
        raise PermissionDenied

    # Laporan lama yang belum pernah dianalisis dianalisis saat pertama dibuka.
    if laporan.status_analisis == 'belum':
        analisis_laporan(laporan)

    kelompok = kelompokkan(laporan)
    jumlah = {kategori: len(item) for kategori, item in kelompok.items()}
    return render(request, 'laporan/detail_laporan.html', {
        'laporan': laporan,
        'akhir_minggu': laporan.periode_minggu + datetime.timedelta(days=4),
        'kelompok': kelompok,
        'jumlah': jumlah,
        'total': sum(jumlah.values()),
        'pilihan_kategori': ItemKlasifikasi.KATEGORI,
    })


@require_POST
@role_required('spv')
def koreksi_kategori(request, pk, item_pk):
    laporan = get_object_or_404(Laporan, pk=pk)
    item = get_object_or_404(ItemKlasifikasi, pk=item_pk, hasil__laporan=laporan)
    kategori = request.POST.get('kategori', '').strip()
    kategori_valid = {kode for kode, _ in ItemKlasifikasi.KATEGORI}

    if kategori and kategori not in kategori_valid:
        messages.error(request, 'Kategori tidak dikenal.')
    else:
        # Kosong berarti kembali mengikuti kategori dari model.
        item.kategori_koreksi = kategori
        item.save(update_fields=['kategori_koreksi'])
        perbarui_ringkasan(laporan)
        if kategori:
            messages.success(request, 'Koreksi kategori tersimpan.')
        else:
            messages.success(request, 'Kategori dikembalikan ke hasil model.')
    return redirect('laporan:detail', pk=laporan.pk)


@require_POST
@role_required('spv')
def tambah_feedback(request, pk):
    laporan = get_object_or_404(Laporan, pk=pk)
    isi = request.POST.get('isi', '').strip()
    if not isi:
        messages.error(request, 'Isi feedback tidak boleh kosong.')
    elif len(isi) > 1000:
        messages.error(request, 'Feedback maksimal 1000 karakter.')
    else:
        Feedback.objects.create(laporan=laporan, penulis=request.user, isi=isi)
        messages.success(request, 'Feedback terkirim.')
    return redirect('laporan:detail', pk=laporan.pk)


@role_required('personel')
def riwayat_laporan(request):
    laporan_list = Laporan.objects.filter(
        personel=request.user
    ).order_by('-periode_minggu')
    return render(request, 'laporan/riwayat_laporan.html', {
        'laporan_list': laporan_list,
    })