from .services import comunicados_urgentes_para_usuario


def comunicados_urgentes(request):
    return {
        'comunicados_urgentes': comunicados_urgentes_para_usuario(
            request.user if request.user.is_authenticated else None,
        ),
    }
