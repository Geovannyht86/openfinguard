# Inicio rápido para desarrolladores

[English](quickstart-developers.md)

De cero a un control que se ejecuta en CI. Todos los comandos se ejecutan desde una copia del
repositorio y con datos sintéticos.

## 1. Instale y mire

```bash
pip install .
openfinguard demo --lang es --format html --output demo.html
openfinguard audit --input examples/datasets/shop_csv --lang es; echo "código $?"
```

La auditoría de la tienda termina en `NO APROBADA` y código 1: un asiento está descuadrado y
una compra se cobró dos veces.

## 2. Entregue sus datos

Elija el camino más corto:

| Usted tiene | Haga |
|---|---|
| Tablas que puede exportar | un CSV por colección en un directorio ([formato](data-format.md#csv)) |
| Un script o una API | escriba el [formato JSON](data-format.md) o construya un `Dataset` en Python |
| PostgreSQL | un [archivo de mapeo](postgresql.md) con nombres de tablas y columnas, y un rol de solo lectura |

No hace falta todo. Con solo `transactions`, las reglas contables quedan como *no aplicables*.
Verifique antes los nombres. Este comando muestra los campos mal escritos, que de otro modo
desactivarían revisiones:

```bash
openfinguard validate exportacion/
```

## 3. Agregue una regla propia

```python
# mis_reglas.py
from decimal import Decimal

from openfinguard import Severity, Violation, invariant


@invariant(
    "TIENDA001",
    severity=Severity.HIGH,
    requires=("transactions",),
    recommendation="Pida que una segunda persona apruebe el pago.",
)
def pago_grande(ds):
    """Ningún pago supera 100."""
    for t in ds.transactions:
        if t.amount is not None and t.amount > Decimal("100"):
            yield Violation(
                f"transaction:{t.id}",
                f"{t.id} mueve {t.amount} {t.currency}",
                {"transaction_id": t.id, "amount": str(t.amount)},
            )
```

```bash
openfinguard audit --input examples/datasets/shop_csv --invariants mis_reglas.py --rules TIENDA
```

El archivo se ejecuta, sin aislamiento: cargue solo código en el que confíe. Más detalles en
[invariants.md](invariants.md) (en inglés).

## 4. Ejecútelo en CI

El flujo de GitHub Actions completo está en la
[versión en inglés](quickstart-developers.md#4-run-it-in-ci). Tres cuidados:

* Los códigos 1, 2 y 3 hacen fallar el trabajo. No convierta el 3 en éxito: significa que algo
  no se revisó.
* El informe contiene la evidencia. Use datos sintéticos o limite quién puede descargarlo.
* Para aceptar un hallazgo conocido, agregue una
  [supresión](configuration.md#suppressions) con motivo y vencimiento, en lugar de subir
  `--fail-on`.

## 5. Úselo desde Python

Vea [api.md](api.md) (en inglés).
