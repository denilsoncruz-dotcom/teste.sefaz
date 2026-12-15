from datetime import datetime, timezone
import json
from pathlib import Path
from bs4 import BeautifulSoup
import requests
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

HOST = "www.nfe.fazenda.gov.br"
PATH = "/portal/disponibilidade.aspx"
URL = f"https://{HOST}{PATH}"
OUT = Path("docs/status.json")
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    )
}


def map_color(img_src: str) -> str:
    src = (img_src or "").lower()
    if "verde" in src:
        return "verde"
    if "amarel" in src:
        return "amarelo"
    return "vermelho"


resp = requests.get(URL, headers=HEADERS, timeout=20, verify=False)
resp.raise_for_status()
soup = BeautifulSoup(resp.text, "html.parser")

mg_row = next(
    (
        tr
        for tr in soup.select("table.tabelaListagemDados tr")
        if tr.find("td") and tr.find("td").get_text(strip=True) == "MG"
    ),
    None,
)

if mg_row is None:
    raise RuntimeError(
        f"Linha MG nao encontrada (status HTTP {resp.status_code}, tamanho {len(resp.text)})."
    )

cols = mg_row.find_all("td")


def cell_state(td) -> str:
    img = td.find("img")
    return map_color(img.get("src", "")) if img else "vermelho"


status = {
    "uf": "MG",
    "atualizado_em": datetime.now(timezone.utc).isoformat(),
    "autorizacao": cell_state(cols[1]),
    "status_servico": cell_state(cols[5]),
    "tempo_medio": cols[6].get_text(strip=True),
}

states = {status["autorizacao"], status["status_servico"]}
status["semaforo"] = (
    "vermelho"
    if "vermelho" in states
    else "amarelo"
    if "amarelo" in states
    else "verde"
)

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
