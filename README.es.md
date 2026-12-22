<div align="center">

<img src="docs/assets/logo.svg" width="72" height="72" alt="">

# OpenFinGuard

**Integridad financiera con evidencia verificable.**

[English](README.md) · [Documentación](docs/README.md) · [Reglas](docs/rules.es.md) · [Cambios](CHANGELOG.md)

</div>

OpenFinGuard comprueba que los libros contables, las transacciones, los préstamos y las
billeteras cuadren. Lee sus datos (JSON, CSV o PostgreSQL, siempre en solo lectura), ejecuta
26 reglas de integridad y las suyas propias, y produce un informe en el que cada hallazgo
muestra la regla, la severidad, la evidencia exacta y qué hacer. Los códigos de salida
permiten usarlo como control en CI/CD.

![Informe HTML en español: NO APROBADA, 47 hallazgos en 120 registros, con la tabla por severidad](docs/assets/report-es.png)

> **Estado: alfa, 0.2.0 en desarrollo. Aún no está en PyPI.** La API y el esquema del informe
> pueden cambiar. OpenFinGuard ejecuta verificaciones automáticas sobre los datos que recibe.
> **No** es una auditoría financiera, una opinión contable ni una certificación regulatoria, y
> un informe sin hallazgos no significa que un sistema sea correcto o cumpla la normativa.

## Pruébelo en dos minutos

Python 3.12 o superior. El núcleo no tiene dependencias y funciona sin conexión.

```bash
git clone https://github.com/Geovannyht86/openfinguard.git
cd openfinguard
pip install .

openfinguard demo --lang es                                    # libros sintéticos con 47 defectos
openfinguard demo --lang es --format html --output demo.html   # el informe de la imagen
```

`demo` también se comprueba a sí mismo: termina con código 0 solo si encuentra cada defecto
sembrado y no encuentra ninguno en la versión limpia de los mismos libros.

Ahora, una tienda pequeña con dos problemas típicos: una factura registrada con el impuesto
equivocado y una compra cobrada dos veces.

```bash
openfinguard audit --input examples/datasets/shop_csv --lang es
```

![Hallazgo LG002: el asiento JE-1003 está descuadrado en 0.45 EUR, con su evidencia y recomendación](docs/assets/finding-es.png)

**Por dónde seguir**

| Usted es | Empiece por |
|---|---|
| Desarrollador que agrega controles a un sistema | [Inicio rápido para desarrolladores](docs/quickstart-developers.es.md) |
| Responsable de control, contabilidad o auditoría | [Inicio rápido para control y auditoría](docs/quickstart-control.es.md) |

## Qué verifica

| Módulo | Reglas | Ejemplos de lo que detecta |
|---|---|---|
| **LedgerGuard** | `LG001`-`LG008` | asientos con débitos distintos de créditos, líneas con ambos lados o ninguno, movimientos huérfanos y duplicados, más decimales de los que admite la moneda, reversiones que no reflejan el original, libros que no cuadran |
| **TransactionGuard** | `TG001`-`TG007` | transacciones duplicadas, un reintento cobrado dos veces, transacciones padre inexistentes, cambios de estado ilegales, pagos estancados, reembolsos sin pago original o que superan el monto original |
| **InvariantGuard** | `LN`, `WL`, `AC` y las suyas | préstamos cuyo capital no coincide con los pagos, billeteras cuyo saldo difiere de sus movimientos, una ecuación contable rota y cualquier regla que escriba en Python |
| **AuditGuard** | - | informes HTML, terminal, JSON, Markdown y SARIF, en español o inglés, con el SHA-256 de los datos y una huella por hallazgo |
| Núcleo | `DQ001` | los registros ilegibles se informan, nunca se descartan en silencio |

## Tres resultados, nunca una aprobación silenciosa

| Resultado | Código | Significado |
|---|---:|---|
| `APROBADA` | 0 | todas las reglas aplicables terminaron y nada alcanzó `--fail-on` (por defecto `low`) |
| `NO APROBADA` | 1 | al menos un hallazgo igual o superior a `--fail-on` |
| error de uso | 2 | entrada ilegible o configuración inválida; no se auditó nada |
| `INCOMPLETA` | 3 | una regla falló o llegó a su límite, no había nada que revisar, hubo registros ilegibles o falló la base de datos. **Nunca la trate como aprobada** |

## Usos frecuentes

```bash
openfinguard audit -i libros.json --format html --lang es -o informe.html
openfinguard audit -i exportacion/ --config openfinguard.toml   # hallazgos aceptados, con vencimiento
openfinguard audit -i libros.json --invariants mis_reglas.py    # ejecuta el archivo: solo código confiable

export OPENFINGUARD_DSN="host=db.interna dbname=contabilidad user=ofg_auditor"
openfinguard audit --postgres mapeo.toml --format json -o informe.json
```

Como biblioteca:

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

## Principios de diseño

* **Dinero exacto.** Los montos son `decimal.Decimal`. Se rechazan los flotantes binarios,
  `NaN` y la notación exponencial, y los totales se calculan en un contexto que falla en lugar
  de redondear.
* **Solo lectura.** La sesión de PostgreSQL se fuerza a solo lectura y se verifica antes de
  leer. Las consultas usan identificadores validados y parámetros enlazados; no hay SQL libre.
* **Ante la duda, no aprueba.** Lo que no se revisó se dice, y nunca es una aprobación.
* **Evidencia reproducible.** Los mismos datos producen el mismo hash, hallazgos y huellas.
* **Privado por diseño.** Sin telemetría, sin servicios y sin acceso a la red, salvo su propia
  base de datos. El informe HTML no tiene scripts y se abre sin conexión.

## Límites conocidos

Los datos deben caber en memoria (unos 400 MiB para 500.000 registros en
[nuestra medición](docs/performance.md)). PostgreSQL es el único adaptador de base de datos.
Revisa los datos que recibe: una transacción que falta tanto en la exportación como en el
libro es invisible.

## Proyecto

[Hoja de ruta](ROADMAP.md) · [Contribuir](CONTRIBUTING.md) · [Seguridad](SECURITY.md) ·
[Código de conducta](CODE_OF_CONDUCT.md) · [Cómo se prueba](docs/testing.md)

OpenFinGuard es un proyecto independiente con [licencia Apache 2.0](LICENSE).
