# Inicio rápido para control y auditoría

[English](quickstart-control.md)

Para quienes responden por las cifras. Necesita que alguien instale la herramienta una vez y
exporte los datos; no necesita programar.

## Qué obtiene

Un solo archivo HTML que se abre en cualquier navegador, sin conexión, y que se imprime bien.
Responde cuatro preguntas:

1. **¿Cuál es el resultado?** `APROBADA`, `NO APROBADA` o `INCOMPLETA`. Incompleta significa
   que una parte del trabajo no se pudo hacer. Nunca es una aprobación.
2. **¿Qué se revisó?** Cuántos registros, qué reglas se ejecutaron, cuáles no aplicaron porque
   no había datos y qué registros no se pudieron leer.
3. **¿Qué está mal?** Cada hallazgo nombra el registro, muestra los montos y dice qué hacer.
4. **¿Se puede repetir?** El SHA-256 identifica los datos exactos. Los mismos datos producen
   los mismos hallazgos, cada uno con una huella que puede citar en un papel de trabajo.

## Su primer informe

```bash
openfinguard demo --lang es --format html --output demo.html
```

Usa libros inventados con 47 defectos sembrados, para que aprenda a leer el informe antes de
usar sus datos. Para los suyos, pida un archivo CSV por tema (plan de cuentas, asientos, líneas
de asiento, transacciones) con los [nombres de columna esperados](data-format.md) y luego:

```bash
openfinguard validate marzo/
openfinguard audit --input marzo/ --lang es --format html --output marzo.html
```

## Cómo leer un hallazgo

| Parte | Uso |
|---|---|
| Severidad | Crítica: el dinero o los libros no cuadran. Alta: falló un control. Media: problema de calidad que puede volverse un error |
| Evidencia | Los valores que comparó la regla. Contrástelos con el documento de origen |
| Recomendación | La corrección habitual. Los asientos registrados se corrigen con otro asiento, no se editan |
| Huella | El mismo problema conserva su huella en la siguiente auditoría. Si cambia un monto, es un hallazgo nuevo |

Empiece por los registros ilegibles (`DQ001`): lo que falta ahí puede causar otros hallazgos.
Después, `LG002` antes que `LG007` y `AC001`: un solo asiento descuadrado descuadra todo el libro.

## Aceptar un hallazgo por un tiempo

Algunos hallazgos son conocidos y ya tienen un plan. Se pueden aceptar en un
[archivo de configuración](configuration.md#suppressions) con el motivo, la persona que los
acepta y una fecha de vencimiento. Siguen en el informe, en su propia sección, y vuelven a
contar cuando pasa la fecha o cambia la evidencia.

## Lo que no demuestra

* No confirma que los datos estén completos ni que sean ciertos. Compara los datos consigo
  mismos. Una venta que nadie registró no aparece.
* No reemplaza a un auditor, un dictamen ni una certificación.
* Un informe sobre una parte de los datos (un mes, una empresa) lo indica, y algunas reglas
  demuestran menos. [Esta tabla](performance.md#what-each-rule-needs-to-see) dice cuáles.

Los informes contienen la evidencia, con montos e identificadores. Guárdelos y compártalos con
el mismo cuidado que los libros.
