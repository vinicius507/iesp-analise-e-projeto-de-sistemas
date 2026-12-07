from typing import Annotated

from fastapi import Depends

from aegir_hotel.http.dependencies import require_json
from aegir_hotel.http.errors import handles_exception
from aegir_hotel.http.routing import APIRouter
from aegir_hotel.modules.conta.schemas import ExclusaoConta
from aegir_hotel.modules.conta.service import ContaService
from aegir_hotel.modules.identidade.cookies import AuthCookiesService
from aegir_hotel.modules.identidade.dependencies import SessaoAtiva
from aegir_hotel.modules.identidade.errors import NaoAutenticado, SenhaAtualIncorreta
from aegir_hotel.modules.reservas.errors import ReservasPagasPorVir

TAGS = [
    {
        "name": "Conta",
        "description": "Exclusão da conta do usuário.",
    },
]

router = APIRouter(prefix="/conta", tags=[tag["name"] for tag in TAGS])


@router.post(
    "/excluir",
    summary="Excluir conta",
    description=(
        "Exclui a conta do usuário da sessão, a partir da senha atual, e remove os "
        "cookies da sessão. A conta excluída não autentica nem renova a sessão. "
        "As reservas pendentes são canceladas, com a cobrança e o PIX. A "
        "aparência e as preferências são apagadas. O nome, o e-mail e o "
        "histórico das reservas ficam com o hotel. O mesmo e-mail pode fazer um "
        "novo cadastro. Uma reserva confirmada com check-in de hoje em diante, "
        "no fuso do hotel, bloqueia a exclusão com `409`. O e-mail da conta "
        "recebe a despedida, com as reservas canceladas. A resposta não tem "
        "corpo."
    ),
    status_code=204,
    response_description="Conta excluída e cookies removidos.",
    dependencies=[Depends(require_json)],
)
@handles_exception(SenhaAtualIncorreta, status_code=403)
@handles_exception(
    ReservasPagasPorVir,
    status_code=409,
    description=(
        "Há reservas pagas por vir. A mensagem cita a mais próxima e diz como "
        "liberar a exclusão."
    ),
)
@handles_exception(NaoAutenticado, status_code=401)
async def excluir_conta(
    data: ExclusaoConta,
    sessao: SessaoAtiva,
    service: Annotated[ContaService, Depends()],
    cookies: Annotated[AuthCookiesService, Depends()],
) -> None:
    await service.excluir(sessao.usuario.id, data)

    cookies.delete()
