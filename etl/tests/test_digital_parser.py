"""Parser da página pública do SIGAA (HTML fictício com a estrutura real do portal)."""
from ranking_etl.digital import parse_portal

COMPLETO = """<html><body><div id="center">
<div id="id-docente"><h3>fulana de tal</h3></div>
<div id="perfil-docente">
  <h4>Perfil Pessoal</h4>
  <dl><dt> Descri&#231;&#227;o pessoal </dt><dd> Professora de Exemplo. Ver https://github.com/fulana-exemplo </dd></dl>
  <dl><dt> Forma&#231;&#227;o acad&#234;mica/profissional (Onde obteve os t&#237;tulos, atua&#231;&#227;o profissional, etc.) </dt>
      <dd> Doutora em Exemplo (2020). </dd></dl>
  <dl><dt> &#193;reas de Interesse <span class="info">(&#225;reas de interesse de ensino e pesquisa)</span></dt>
      <dd> Dados abertos. </dd></dl>
  <dl><dt> Curr&#237;culo Lattes: </dt>
      <dd><a href="http://lattes.cnpq.br/1234567890123456" target="_blank" id="endereco-lattes">x</a></dd></dl>
</div>
<div id="formacao-academica"><h4>Forma&#231;&#227;o Acad&#234;mica</h4><table><tr><td>Doutorado</td></tr></table></div>
<script>var curriculo = { "dataatualizacao": "15102026", "dadosgerais": {
  "cidadenascimento": "NAO DEVE SER EXTRAIDA", "endereco": {"homepage": "https://fulana.exemplo.org/pesquisa"}}};</script>
</div></body></html>"""

VAZIO = """<div id="perfil-docente">
  <dl><dt> Descri&#231;&#227;o pessoal </dt><dd> Descri&#231;&#227;o pessoal n&#227;o informada </dd></dl>
  <dl><dt> Forma&#231;&#227;o acad&#234;mica/profissional (Onde...) </dt><dd> n&#227;o informada </dd></dl>
  <dl><dt> &#193;reas de Interesse <span class="info">(...)</span></dt><dd> n&#227;o informadas </dd></dl>
  <dl><dt> Curr&#237;culo Lattes: </dt><dd> link n&#227;o informado </dd></dl>
</div>
<div id="formacao-academica"><h4>Forma&#231;&#227;o Acad&#234;mica</h4><p class="vazio">Forma&#231;&#227;o acad&#234;mica n&#227;o cadastrada</p></div>
<script>{"homepage": "http://www.nei.ufrn.br"}</script>"""


def test_perfil_completo():
    p = parse_portal(COMPLETO)
    assert p["tem_descricao"] and p["tem_formacao_texto"] and p["tem_areas_interesse"]
    assert p["tem_lattes"] and p["tem_formacao_cadastrada"]
    assert p["lattes_url"] == "http://lattes.cnpq.br/1234567890123456"
    assert p["lattes_atualizacao"] == "2026-10-15"
    assert p["canais"] == "https://fulana.exemplo.org/pesquisa|https://github.com/fulana-exemplo"


def test_minimizacao_nao_extrai_dados_pessoais():
    p = parse_portal(COMPLETO)
    assert "NAO DEVE SER EXTRAIDA" not in str(p.values())
    assert set(p) == {"tem_descricao", "tem_formacao_texto", "tem_areas_interesse", "tem_lattes",
                      "lattes_url", "tem_formacao_cadastrada", "lattes_atualizacao", "canais",
                      "pagina_valida"}


def test_perfil_vazio_e_site_institucional_nao_conta_como_canal():
    p = parse_portal(VAZIO)
    assert not any([p["tem_descricao"], p["tem_formacao_texto"], p["tem_areas_interesse"],
                    p["tem_lattes"], p["tem_formacao_cadastrada"]])
    assert p["canais"] == "" and p["lattes_atualizacao"] is None and p["pagina_valida"]
