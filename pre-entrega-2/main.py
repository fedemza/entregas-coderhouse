"""Mini-script de prueba: un caso claro y uno ambiguo (prueba de estrés).

Uso:  python main.py            (ejemplos incluidos)
      python main.py "texto"    (tu propio texto)
"""

import asyncio
import logging
import sys

from chain import ExtraccionError, construir_cadena, crear_modelo, process_text

EJEMPLOS = [
    "Nuestra API en FastAPI usa Redis como caché y persiste en PostgreSQL. "
    "Desde ayer, con más de 500 usuarios concurrentes, aparece "
    "'FATAL: remaining connection slots are reserved' y se caen las peticiones.",
    "Che, desde que tocaron eso ayer anda medio raro, fijate cuando puedas.",
]


async def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    try:
        cadena = construir_cadena(crear_modelo())
    except ValueError as exc:
        print(f"Error de configuración: {exc}")
        return 1

    for texto in sys.argv[1:] or EJEMPLOS:
        print(f"\n--- Texto ---\n{texto}\n")
        try:
            resultado = await process_text(texto, cadena)
        except ExtraccionError as exc:
            print(f"No se pudo extraer: {exc}")
        except Exception as exc:  # errores del proveedor (red, API key, etc.)
            print(f"Error al llamar al modelo: {type(exc).__name__}: {exc}")
            return 1
        else:
            print(resultado.model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
