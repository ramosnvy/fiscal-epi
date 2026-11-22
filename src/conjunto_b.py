"""Qual conjunto é usado no teste de transferência (Opção B).

"externas": imagens de licença aberta obtidas pelo Openverse (NÃO são próprias).
"proprias": fotos encenadas pela equipe (o que a especificação pede por padrão).
"""
CONJUNTO_B = "externas"

_CFG = {
    "externas": {"tag": "externas", "dir": "dados_externos", "nome": "imagens externas",
                 "Nome": "Imagens externas", "curto": "externas", "fig": "fig_exemplos_externas.png"},
    "proprias": {"tag": "proprias", "dir": "dados_proprios", "nome": "imagens próprias",
                 "Nome": "Imagens próprias", "curto": "próprias", "fig": "fig_exemplos_proprias.png"},
}
CFG = _CFG[CONJUNTO_B]
