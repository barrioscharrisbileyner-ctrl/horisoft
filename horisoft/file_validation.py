from pathlib import Path
from uuid import uuid4

from django.core.exceptions import ValidationError

MAX_RECEIPT_SIZE = 5 * 1024 * 1024
ALLOWED_RECEIPT_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.pdf'}


def private_receipt_path(instance, filename):
    extension = Path(filename).suffix.lower()
    return f'comprobantes/{instance._meta.app_label}/{uuid4().hex}{extension}'


def private_inventory_document_path(instance, filename):
    extension = Path(filename).suffix.lower()
    return f'documentos/inventario/{uuid4().hex}{extension}'


def _validar_archivo(uploaded_file, etiqueta):
    extension = Path(uploaded_file.name).suffix.lower()
    if extension not in ALLOWED_RECEIPT_EXTENSIONS:
        raise ValidationError(f'El {etiqueta} debe ser JPG, PNG o PDF.')
    if uploaded_file.size > MAX_RECEIPT_SIZE:
        raise ValidationError(f'El {etiqueta} no puede superar 5 MB.')

    if getattr(uploaded_file, '_committed', False):
        return

    position = uploaded_file.tell()
    uploaded_file.seek(0)
    signature = uploaded_file.read(8)
    uploaded_file.seek(position)

    signatures = {
        '.jpg': signature.startswith(b'\xff\xd8\xff'),
        '.jpeg': signature.startswith(b'\xff\xd8\xff'),
        '.png': signature.startswith(b'\x89PNG\r\n\x1a\n'),
        '.pdf': signature.startswith(b'%PDF-'),
    }
    if not signatures[extension]:
        raise ValidationError('La firma del archivo no corresponde a su extensión.')


def validate_private_receipt(uploaded_file):
    _validar_archivo(uploaded_file, 'comprobante')


def validate_private_document(uploaded_file):
    _validar_archivo(uploaded_file, 'documento')
