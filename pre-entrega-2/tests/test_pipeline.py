"""Prueba los clientes reales de LangChain contra un servidor local simulado."""

import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI

from chain import ExtraccionError, construir_cadena, process_text

VALIDO = {
    "tecnologias": ["FastAPI", "Redis"],
    "nivel_de_criticidad": "alta",
    "resumen_tecnico": "API con caché en Redis que rechaza conexiones.",
}
VACIO = {**VALIDO, "tecnologias": []}
CORTADO = '{"tecnologias": ["Fast'


def respuesta_openai(argumentos, truncada):
    texto = argumentos if isinstance(argumentos, str) else json.dumps(argumentos)
    llamada = {
        "id": "c1",
        "type": "function",
        "function": {"name": "AnalisisTecnico", "arguments": texto},
    }
    return {
        "id": "x",
        "object": "chat.completion",
        "created": 0,
        "model": "gpt-4o-mini",
        "choices": [
            {
                "index": 0,
                "finish_reason": "length" if truncada else "stop",
                "message": {"role": "assistant", "content": None, "tool_calls": [llamada]},
            }
        ],
    }


def respuesta_anthropic(argumentos, truncada):
    return {
        "id": "x",
        "type": "message",
        "role": "assistant",
        "model": "claude-haiku-5-5",
        "stop_reason": "max_tokens" if truncada else "tool_use",
        "content": [
            {
                "type": "tool_use",
                "id": "t1",
                "name": "AnalisisTecnico",
                "input": {} if isinstance(argumentos, str) else argumentos,
            }
        ],
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }


@pytest.fixture(params=["openai", "anthropic"])
def simulador(request):
    """Devuelve (ejecutar, pedidos) para cada proveedor."""
    cola, pedidos = [], []
    armar = respuesta_openai if request.param == "openai" else respuesta_anthropic

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            largo = int(self.headers["Content-Length"])
            pedidos.append(json.loads(self.rfile.read(largo)))
            actual = cola.pop(0) if len(cola) > 1 else cola[0]
            cuerpo = json.dumps(armar(actual, actual == CORTADO)).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)

        def log_message(self, *args):
            pass

    servidor = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{servidor.server_port}"

    def ejecutar(*respuestas):
        cola.extend(respuestas)
        if request.param == "openai":
            modelo = ChatOpenAI(model="gpt-4o-mini", api_key="test", base_url=url)
        else:
            modelo = ChatAnthropic(model="claude-haiku-5-5", api_key="test", base_url=url)
        cadena = construir_cadena(modelo, esperar_entre_intentos=False)
        return asyncio.run(process_text("FastAPI y Redis fallan", cadena))

    yield ejecutar, pedidos
    servidor.shutdown()
    servidor.server_close()


def test_respuesta_valida(simulador):
    ejecutar, pedidos = simulador
    assert ejecutar(VALIDO).tecnologias == ["FastAPI", "Redis"]
    assert len(pedidos) == 1


@pytest.mark.parametrize("mala", [VACIO, CORTADO], ids=["incompleta", "truncada"])
def test_reintenta_y_se_recupera(simulador, mala):
    ejecutar, pedidos = simulador
    assert ejecutar(mala, VALIDO).nivel_de_criticidad.value == "alta"
    assert len(pedidos) == 2


def test_falla_despues_de_tres_intentos(simulador):
    ejecutar, pedidos = simulador
    with pytest.raises(ExtraccionError):
        ejecutar(VACIO)
    assert len(pedidos) == 3
