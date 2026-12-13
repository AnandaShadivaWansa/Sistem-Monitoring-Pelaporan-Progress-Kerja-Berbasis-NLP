import io
import os
import uuid
import zipfile

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET

from .models import Lampiran

LAMPIRAN_MAKS_BYTE = 5 * 1024 * 1024
LAMPIRAN_EKSTENSI = ('.docx', '.pdf', '.txt')


def validasi_lampiran(berkas):
    ekstensi = os.path.splitext(berkas.name)[1].lower()
    if ekstensi not in LAMPIRAN_EKSTENSI:
        raise ValidationError('Format berkas harus DOCX, PDF, atau TXT.')
    if berkas.size == 0:
        raise ValidationError('Berkas kosong.')
    if berkas.size > LAMPIRAN_MAKS_BYTE:
        raise ValidationError(
            f'Ukuran berkas melebihi {LAMPIRAN_MAKS_BYTE // (1024 * 1024)} MB.'
        )

    berkas.seek(0)
    isi = berkas.read()
    berkas.seek(0)

    if ekstensi == '.pdf' and not isi.startswith(b'%PDF-'):
        raise ValidationError('Isi berkas bukan PDF yang valid.')
    if ekstensi == '.docx' and not _docx_valid(isi):
        raise ValidationError('Isi berkas bukan DOCX yang valid.')
    if ekstensi == '.txt':
        try:
            isi.decode('utf-8')
        except UnicodeDecodeError:
            raise ValidationError(
                'Berkas TXT harus disimpan dengan kodifikasi UTF-8.'
            )


def _docx_valid(isi):
    try:
        with zipfile.ZipFile(io.BytesIO(isi)) as arsip:
            return 'word/document.xml' in arsip.namelist()
    except zipfile.BadZipFile:
        return False


def simpan_lampiran(laporan, berkas):
    ekstensi = os.path.splitext(berkas.name)[1].lower()
    lampiran = Lampiran(
        laporan=laporan,
        nama_file_asli=os.path.basename(berkas.name)[:255],
        tipe_file=ekstensi,
        ukuran_byte=berkas.size,
    )
    berkas.seek(0)
    # Nama di server diacak agar tidak bentrok dan tidak memperlihatkan nama asli
    lampiran.file.save(f'{uuid.uuid4().hex}{ekstensi}', berkas, save=False)
    lampiran.save()
    return lampiran


@login_required
@require_GET
def unduh_lampiran(request, pk, lampiran_pk):
    lampiran = get_object_or_404(
        Lampiran.objects.select_related('laporan'),
        pk=lampiran_pk,
        laporan_id=pk,
    )
    laporan = lampiran.laporan
    if laporan.personel_id != request.user.pk and request.user.role != 'spv':
        raise PermissionDenied

    if not lampiran.file.storage.exists(lampiran.file.name):
        raise Http404('Berkas tidak ditemukan.')

    return FileResponse(
        lampiran.file.open('rb'),
        as_attachment=True,
        filename=lampiran.nama_file_asli,
    )