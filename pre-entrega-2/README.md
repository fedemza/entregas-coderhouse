# Pre-entrega 2: Pipeline de extracción de entidades técnicas

Recibe un párrafo (descripción de arquitectura o log de error) y devuelve un objeto validado con Pydantic.

```
texto -> ChatPromptTemplate -> modelo.with_structured_output() -> validación
         \______________________ .with_retry(), 3 intentos _______________/
```

## Instalación

Requiere Python 3.10 o superior.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Completá en `.env` la key del proveedor (`LLM_PROVIDER=openai` o `anthropic`).

## Uso

```bash
python main.py
python main.py "El worker de Celery no conecta con RabbitMQ"
```

`main.py` corre por defecto un caso claro y uno ambiguo. Desde código:

```python
from chain import process_text

resultado = await process_text("La API en FastAPI agota las conexiones a PostgreSQL")
```

## Ejemplo de salida

Ejemplo ilustrativo del formato; el contenido depende del modelo.

```json
{
  "tecnologias": ["FastAPI", "Redis", "PostgreSQL"],
  "nivel_de_criticidad": "alta",
  "resumen_tecnico": "API con caché en Redis y persistencia en PostgreSQL; cuello de botella en conexiones concurrentes."
}
```

## Validación y reintentos

| Situación | Qué pasa |
| --- | --- |
| Respuesta cortada (`finish_reason=length` / `stop_reason=max_tokens`) | Se descarta y se reintenta. |
| JSON mal formado, campos faltantes, enum inválido o lista vacía | Se reintenta. |
| Tres respuestas inválidas | `ExtraccionError`. |
| El modelo rechaza el pedido | `ExtraccionError`, sin reintento. |
| Errores de red o 429 | Los reintenta el SDK del proveedor. |

Con un texto ambiguo sin tecnologías, el prompt le pide al modelo no inventar. La lista queda vacía, el esquema la rechaza y, tras tres intentos, se informa el error.

## Archivos

- `schemas.py`: modelo `AnalisisTecnico`.
- `chain.py`: prompt, cadena LCEL, reintentos y `process_text()`.
- `main.py`: mini-script de prueba asíncrono.

## Tests

No necesitan API key: usan un servidor local que simula a OpenAI y Anthropic.

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```
