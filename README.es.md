# OpenFinGuard

[English](README.md)

Framework de código abierto para verificar la **integridad financiera, contable y
transaccional** de aplicaciones y bases de datos.

OpenFinGuard lee sus datos (una exportación JSON o una base de datos PostgreSQL,
siempre en solo lectura), ejecuta reglas de integridad y produce un informe en el
que cada hallazgo identifica la regla, la severidad, la evidencia exacta y una
recomendación. Los códigos de salida permiten usarlo como control en CI/CD.

> **Estado: alfa (v0.1.0).** La API y el esquema del informe aún pueden cambiar.
> OpenFinGuard ejecuta verificaciones automáticas sobre los datos que recibe.
> **No** es una auditoría financiera, una opinión contable ni una certificación
> regulatoria, y un informe sin hallazgos no significa que un sistema sea
> correcto o cumpla la normativa.

## Qué verifica

| Módulo | Reglas | Ejemplos de lo que detecta |
|---|---|---|
| **LedgerGuard** | `LG001`-`LG007` | asientos que no son de partida doble, débitos distintos de créditos por asiento y moneda, líneas con ambos lados o ninguno, movimientos huérfanos, más decimales de los que admite la moneda (ISO 4217), reversiones que no reflejan el original o que se repiten, balance de comprobación del libro completo |
| **TransactionGuard** | `TG001`-`TG006` | identificadores duplicados, claves de idempotencia reutilizadas con otro contenido o ejecutadas dos veces, identificadores sucios o que colisionan, transacciones padre inexistentes, transiciones de estado ilegales, transacciones incompletas o estancadas, reembolsos que superan el monto original |
| **InvariantGuard** | propias + paquetes `LN`, `WL`, `AC` | motor para invariantes personalizados (`@invariant`, `RecordInvariant`) y paquetes listos para préstamos, billeteras digitales y contabilidad genérica (ecuación contable, saldos normales) |
| **AuditGuard** | - | informes en terminal, JSON (`openfinguard.report/v2`) y Markdown, con el SHA-256 del conjunto de datos y una huella por hallazgo |
| Núcleo | `DQ001` | los registros ilegibles (por ejemplo `"12,50"` como monto o un flotante binario) se reportan, nunca se descartan en silencio |

Ejecute `openfinguard rules` para ver la lista completa, o consulte [docs/rules.md](docs/rules.md).

## Instalación

Aún no está publicado en PyPI (el nombre `openfinguard` estaba libre en PyPI al preparar la v0.1.0).
Instalación desde el código fuente:

```bash
git clone https://github.com/Geovannyht86/openfinguard.git
cd openfinguard
pip install .                 # núcleo: sin dependencias en tiempo de ejecución
pip install ".[postgres]"     # agrega el adaptador PostgreSQL de solo lectura (psycopg 3)
```

Requiere Python 3.12 o superior.

## Inicio rápido

```bash
openfinguard demo
```

`demo` audita libros sintéticos incorporados que contienen 40 defectos
sembrados, imprime el informe y comprueba que se encontró cada defecto y que la
versión limpia de los mismos libros no produce hallazgos. Termina con código `0`
cuando esa autocomprobación es satisfactoria.

Auditar un archivo JSON:

```bash
openfinguard validate examples/datasets/ecommerce_payments.json
openfinguard audit --input examples/datasets/ecommerce_payments.json
openfinguard audit --input libros.json --format markdown --output informe.md --fail-on high
```

Auditar PostgreSQL (la cadena de conexión se lee de una variable de entorno, nunca de un archivo ni de la línea de comandos):

```bash
export OPENFINGUARD_DSN="host=db.interna dbname=contabilidad user=ofg_auditor"
openfinguard audit --postgres examples/postgres/mapping.toml --format json
```

Vea [docs/postgresql.md](docs/postgresql.md) (en inglés) para el formato del mapeo y el modelo de seguridad.

### Códigos de salida

| Código | Significado |
|---:|---|
| 0 | auditoría completa, ningún hallazgo igual o superior a `--fail-on` (por defecto `low`; `info` nunca falla) |
| 1 | auditoría completa, con hallazgos iguales o superiores a `--fail-on` |
| 2 | error de uso, entrada ilegible o configuración inválida |
| 3 | auditoría incompleta: una regla falló, una regla alcanzó `--max-findings-per-rule` (puede haber hallazgos no vistos) o la base de datos falló. Nunca lo trate como aprobado |

## Uso como biblioteca

```python
from decimal import Decimal
from openfinguard import (
    Dataset,
    Engine,
    JournalEntry,
    Posting,
    Severity,
    Violation,
    default_rules,
    invariant,
)
from openfinguard.audit import render_json


@invariant(
    "APP001",
    severity=Severity.HIGH,
    requires=("postings",),
    recommendation="Liquide la cuenta puente antes de cerrar el período.",
)
def cuenta_puente_vacia(ds):
    """La cuenta puente 1999 no tiene saldo."""
    neto = sum((p.debit - p.credit for p in ds.postings if p.account == "1999"), Decimal(0))
    if neto:
        yield Violation("account:1999", f"la cuenta puente tiene {neto}", {"neto": str(neto)})


libros = Dataset.build(
    entries=[JournalEntry("E1")],
    postings=[
        Posting("P1", "E1", "1000", "USD", debit=Decimal("10.00")),
        Posting("P2", "E1", "4000", "USD", credit=Decimal("10.00")),
    ],
)
informe = Engine([*default_rules(), cuenta_puente_vacia]).run(libros)
print(render_json(informe))
```

Los mensajes de los hallazgos incorporados están en inglés en esta versión; la
traducción está en el [ROADMAP.md](ROADMAP.md).

## Principios de diseño

* **Dinero exacto.** Los montos son `decimal.Decimal`. Se rechazan los flotantes
  binarios, `NaN`, `Infinity` y la notación exponencial; los totales se calculan
  en un contexto que lanza un error en vez de redondear.
* **Solo lectura.** El motor nunca escribe. El adaptador de PostgreSQL fuerza una
  sesión de solo lectura, la verifica y solo ejecuta `SELECT` construidos con
  identificadores validados.
* **Sin resultados silenciosos.** Una regla que falla, o que alcanza su límite
  de hallazgos, deja la auditoría *incompleta* (código 3, fail-closed); los
  registros ilegibles son hallazgos; el límite de filas detiene la auditoría en
  lugar de truncarla.
* **Evidencia reproducible.** Cada hallazgo incluye los valores usados para
  decidirlo y una huella estable; cada informe incluye el SHA-256 de los datos.
* **Sin servicios externos.** El núcleo no tiene dependencias en tiempo de
  ejecución y funciona sin conexión.

## Proyecto

* Documentación: [docs/](docs/) (en inglés).
* Hoja de ruta: [ROADMAP.md](ROADMAP.md) - Cambios: [CHANGELOG.md](CHANGELOG.md)
* Contribuir: [CONTRIBUTING.md](CONTRIBUTING.md) - Seguridad: [SECURITY.md](SECURITY.md)
* Código de conducta: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)

OpenFinGuard es un proyecto independiente, distribuido bajo la [Licencia Apache 2.0](LICENSE).
