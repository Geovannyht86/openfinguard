"""Report languages.

English is the source language: rules write their messages in English. Spanish text is
derived from the finding's *evidence*, which has no language, so a translation can never
change what a rule decided, and the fingerprint (rule, subject, evidence) is the same in
every language. Anything without a translation, such as a custom invariant, is shown as
its author wrote it.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from datetime import datetime
from functools import cache
from typing import Any

from openfinguard.findings import Finding

LANGUAGES = ("en", "es")

#: Fixed texts of the reports, per language. Both languages must have the same keys.
LABELS: dict[str, dict[str, str]] = {
    "en": {
        "markdown_title": "OpenFinGuard audit report",
        "report_title": "Financial integrity report",
        "audit_of": "audit of",
        "status_pass": "PASS",
        "status_fail": "FAIL",
        "status_incomplete": "INCOMPLETE",
        "verdict_pass": "Every rule that applied ran to the end, and no finding reached the "
        "failure threshold.",
        "verdict_fail": "The audit ran to the end and at least one finding reached the failure "
        "threshold.",
        "verdict_incomplete": "Part of the audit could not be done. This is not a pass: problems "
        "may exist that were never seen.",
        "reason_rule_error": "A rule stopped with an error. Fix the error below and audit again.",
        "reason_findings_truncated": "A rule reached its finding limit; unseen findings may "
        "exist. Raise --max-findings-per-rule or fix the reported ones.",
        "reason_nothing_checked": "No rule had data to check. Look for empty input, a mistyped "
        "table name or a rule selection that leaves nothing.",
        "reason_unreadable_records": "Some records could not be read, so no rule checked them. "
        "Run DQ001 to list them.",
        "severity": "Severity",
        "critical": "Critical",
        "high": "High",
        "medium": "Medium",
        "low": "Low",
        "info": "Info",
        "findings": "Findings",
        "no_findings": "No findings.",
        "records": "Records",
        "unreadable_records": "Unreadable records",
        "rules_run": "Rules run",
        "rules": "Rules",
        "rule": "Rule",
        "name": "Name",
        "module": "Module",
        "status": "Status",
        "result": "Result",
        "passed": "Passed",
        "failed": "Findings",
        "not_applicable": "Not applicable",
        "error": "Error",
        "errors": "Errors",
        "truncated": "Truncated",
        "summary": "Summary",
        "dataset": "Dataset",
        "source": "Source",
        "generated_at": "Generated at",
        "tool_version": "Tool version",
        "fail_on": "Fails on",
        "and_above": "and above",
        "overrides": "Precision overrides",
        "ignored_fields": "Fields not used by any check",
        "filters": "Only these rows were read",
        "policy": "Policy in force",
        "suppressed": "Suppressed findings",
        "suppressed_help": "Real findings that someone accepted until a date. They do not count "
        "for the result.",
        "inactive_suppressions": "Suppressions without effect",
        "expired": "expired",
        "unmatched": "matches no finding",
        "approved_by": "accepted by",
        "until": "until",
        "message": "Finding",
        "evidence": "Evidence",
        "recommendation": "Recommendation",
        "fingerprint": "Fingerprint",
        "subject": "Subject",
        "show": "Show",
        "all": "All",
        "theme": "Theme",
        "auto": "Auto",
        "light": "Light",
        "dark": "Dark",
        "skip": "Skip to findings",
        "contents": "Contents",
        "none": "none",
        "yes": "yes",
        "no": "no",
        "na_help": "The data has nothing these rules can check. They did not pass.",
        "disclaimer": "OpenFinGuard reports automated integrity checks on the data it was given. "
        "It is not a financial audit, an accounting opinion or a regulatory certification.",
    },
    "es": {
        "markdown_title": "Informe de auditoría de OpenFinGuard",
        "report_title": "Informe de integridad financiera",
        "audit_of": "auditoría de",
        "status_pass": "APROBADA",
        "status_fail": "NO APROBADA",
        "status_incomplete": "INCOMPLETA",
        "verdict_pass": "Todas las reglas aplicables terminaron y ningún hallazgo alcanzó el "
        "umbral de falla.",
        "verdict_fail": "La auditoría terminó y al menos un hallazgo alcanzó el umbral de falla.",
        "verdict_incomplete": "Parte de la auditoría no se pudo realizar. Esto no es una "
        "aprobación: puede haber problemas que nadie vio.",
        "reason_rule_error": "Una regla se detuvo por un error. Corrija el error indicado abajo y "
        "vuelva a auditar.",
        "reason_findings_truncated": "Una regla alcanzó su límite de hallazgos; puede haber otros "
        "no vistos. Aumente --max-findings-per-rule o corrija los reportados.",
        "reason_nothing_checked": "Ninguna regla tuvo datos que revisar. Verifique si la entrada "
        "está vacía, si el nombre de una tabla tiene un error o si la selección de reglas no "
        "deja ninguna.",
        "reason_unreadable_records": "Algunos registros no se pudieron leer, así que ninguna "
        "regla los revisó. Ejecute DQ001 para listarlos.",
        "severity": "Severidad",
        "critical": "Crítica",
        "high": "Alta",
        "medium": "Media",
        "low": "Baja",
        "info": "Informativa",
        "findings": "Hallazgos",
        "no_findings": "Sin hallazgos.",
        "records": "Registros",
        "unreadable_records": "Registros ilegibles",
        "rules_run": "Reglas ejecutadas",
        "rules": "Reglas",
        "rule": "Regla",
        "name": "Nombre",
        "module": "Módulo",
        "status": "Estado",
        "result": "Resultado",
        "passed": "Sin hallazgos",
        "failed": "Con hallazgos",
        "not_applicable": "No aplicable",
        "error": "Error",
        "errors": "Errores",
        "truncated": "Truncada",
        "summary": "Resumen",
        "dataset": "Conjunto de datos",
        "source": "Origen",
        "generated_at": "Generado",
        "tool_version": "Versión",
        "fail_on": "Falla desde",
        "and_above": "o superior",
        "overrides": "Precisiones modificadas",
        "ignored_fields": "Campos que ninguna revisión usa",
        "filters": "Solo se leyeron estas filas",
        "policy": "Política aplicada",
        "suppressed": "Hallazgos suprimidos",
        "suppressed_help": "Hallazgos reales que alguien aceptó hasta una fecha. No cuentan para "
        "el resultado.",
        "inactive_suppressions": "Supresiones sin efecto",
        "expired": "vencida",
        "unmatched": "no corresponde a ningún hallazgo",
        "approved_by": "aceptado por",
        "until": "hasta",
        "message": "Hallazgo",
        "evidence": "Evidencia",
        "recommendation": "Recomendación",
        "fingerprint": "Huella",
        "subject": "Objeto",
        "show": "Mostrar",
        "all": "Todas",
        "theme": "Tema",
        "auto": "Automático",
        "light": "Claro",
        "dark": "Oscuro",
        "skip": "Ir a los hallazgos",
        "contents": "Contenido",
        "none": "ninguno",
        "yes": "sí",
        "no": "no",
        "na_help": "Los datos no tienen nada que estas reglas puedan revisar. No se aprobaron.",
        "disclaimer": "OpenFinGuard informa revisiones automáticas de integridad sobre los datos "
        "que recibió. No es una auditoría financiera, un dictamen contable ni una certificación "
        "regulatoria.",
    },
}

#: rule id -> (name, description, recommendation)
_RULES_ES: dict[str, tuple[str, str, str]] = {
    "DQ001": (
        "Registro ilegible",
        "Todos los registros de entrada se pueden leer: tienen los campos obligatorios y sus "
        "montos son decimales exactos. Los que no cumplen se excluyen de las demás revisiones y "
        "se informan aquí.",
        "Corrija el registro en su origen. Mientras tanto, el registro excluido puede afectar el "
        "resultado de otras reglas.",
    ),
    "LG001": (
        "Partida doble",
        "Todo asiento contable necesita al menos una línea débito y una línea crédito (mínimo dos "
        "líneas).",
        "Registre la contrapartida que falta o anule el asiento con una reversión formal.",
    ),
    "LG002": (
        "Asiento cuadrado",
        "En cada asiento, el total de débitos es igual al total de créditos en cada moneda.",
        "Ubique la línea con el monto o el lado equivocado y corríjala con un asiento de ajuste; "
        "nunca edite líneas ya contabilizadas.",
    ),
    "LG003": (
        "Lado de la línea",
        "Cada línea es débito o crédito: exactamente un lado es positivo, el otro es cero y "
        "ningún monto es negativo.",
        "Separe las líneas que tienen débito y crédito a la vez, elimine las líneas en cero y "
        "exprese los montos negativos en el lado contrario.",
    ),
    "LG004": (
        "Movimientos huérfanos",
        "Toda línea pertenece a un asiento existente y a una cuenta del plan de cuentas (cada "
        "revisión se hace solo cuando se entregan esos datos de referencia).",
        "Restaure el encabezado o la cuenta que falta, o mueva la línea al asiento correcto; "
        "agregue una llave foránea para que la base de datos rechace huérfanos.",
    ),
    "LG005": (
        "Precisión monetaria",
        "Los montos usan un código de moneda ISO 4217 válido y no tienen más decimales de los que "
        "permite la moneda (por ejemplo, 2 en USD, 0 en JPY, 3 en KWD).",
        "Redondee donde se crea el monto, con un modo de redondeo explícito y documentado, y "
        "guarde los montos en una columna decimal de escala fija.",
    ),
    "LG006": (
        "Consistencia de reversiones",
        "Una reversión apunta a otro asiento existente, lo reversa una sola vez, lo refleja con "
        "exactitud (mismas cuentas y monedas con débitos y créditos invertidos) y las cadenas de "
        "reversiones nunca forman un ciclo.",
        "Genere las reversiones a partir de las líneas del asiento original en lugar de "
        "digitarlas, y exija una sola reversión por asiento con una restricción única.",
    ),
    "LG007": (
        "Balance de comprobación",
        "En todo el libro, el total de débitos es igual al total de créditos en cada moneda.",
        "Ejecute LG002 y LG004 para ubicar las líneas descuadradas o huérfanas que causan la "
        "diferencia del libro.",
    ),
    "LG008": (
        "Registros contables duplicados",
        "Los identificadores de asiento son únicos, los de línea son únicos dentro de su asiento "
        "y el plan de cuentas define cada cuenta y moneda una sola vez y sin contradicciones.",
        "Averigüe si el registro se cargó o se contabilizó dos veces: un asiento cuadrado y "
        "duplicado sigue cuadrando, pero dobla los montos. Elimine la copia en el origen y "
        "agregue una restricción única.",
    ),
    "TG001": (
        "Transacción duplicada",
        "Los identificadores de transacción son únicos.",
        "Determine si el dinero se movió dos veces; conserve un registro, reverse el otro en el "
        "libro y agregue una restricción única sobre el identificador.",
    ),
    "TG002": (
        "Clave de idempotencia",
        "Una clave de idempotencia corresponde a una sola transacción. Una clave reutilizada con "
        "otro contenido es un conflicto; una clave que produjo varias transacciones con el mismo "
        "contenido indica que un reintento se ejecutó más de una vez.",
        "Guarde la clave con una restricción única y devuelva el resultado original en cada "
        "reintento; rechace una clave reutilizada con otro contenido.",
    ),
    "TG003": (
        "Consistencia de identificadores",
        "Los identificadores están limpios (sin espacios en los extremos ni caracteres de "
        "control), no coinciden entre sí al normalizar mayúsculas y Unicode, y las referencias al "
        "padre apuntan a una transacción existente con la misma moneda y cuenta, sin ciclos.",
        "Normalice los identificadores en la entrada de la API y exija integridad referencial "
        "entre las transacciones hijas (reembolsos, reversiones) y su padre.",
    ),
    "TG004": (
        "Estados compatibles",
        "Los estados pertenecen a la máquina de estados, los historiales solo usan transiciones "
        "permitidas y terminan en el estado actual, y los reembolsos solo apuntan a pagos "
        "reembolsables.",
        "Controle la máquina de estados en un solo lugar (restricción de base de datos o servicio "
        "de dominio) e investigue cómo ocurrió la transición no permitida.",
    ),
    "TG005": (
        "Transacción incompleta",
        "Las transacciones tienen monto, moneda, estado y cuenta; los montos son positivos y, "
        "cuando se indica una fecha de corte, nada permanece en curso más tiempo del permitido.",
        "Complete o cancele la transacción por el flujo normal y agregue restricciones NOT NULL y "
        "CHECK; genere alertas para transacciones detenidas.",
    ),
    "TG006": (
        "Límite de reembolso",
        "Los reembolsos de un pago (sin contar los fallidos o cancelados) usan su moneda y nunca "
        "superan su monto. Un reembolso cuyo pago original se desconoce no se puede verificar y se "
        "informa con severidad media.",
        "Vincule cada reembolso con su pago original, bloquee ese pago mientras reembolsa y "
        "verifique el saldo reembolsable dentro de la misma transacción de base de datos.",
    ),
    "TG007": (
        "Formato monetario de la transacción",
        "Las transacciones usan un código de moneda ISO 4217 válido y no tienen más decimales de "
        "los que permite la moneda (la misma revisión que LG005 hace sobre las líneas contables).",
        "Valide el código de moneda y redondee, con un modo documentado, donde se crea la "
        "transacción.",
    ),
    "LN001": (
        "Aplicación del pago",
        "Cada pago de préstamo está aplicado por completo: capital + intereses + cargos = monto.",
        "Repita la aplicación del pago y guarde todos sus componentes de forma atómica.",
    ),
    "LN002": (
        "Saldo de capital",
        "Saldo de capital = capital original - capital pagado; nunca es negativo, coincide con el "
        "saldo informado y es cero en préstamos cerrados.",
        "Recalcule el saldo a partir del historial de pagos y corríjalo con una transacción de "
        "ajuste; devuelva cualquier pago en exceso.",
    ),
    "LN003": (
        "Pago de préstamo huérfano",
        "Todo pago pertenece a un préstamo existente.",
        "Asocie el pago a su préstamo o llévelo a una cuenta puente para revisión.",
    ),
    "LN004": (
        "Registros de préstamo duplicados",
        "Los identificadores de préstamos y de sus pagos son únicos.",
        "Verifique si el pago se aplicó dos veces; conserve un registro y agregue una restricción "
        "única.",
    ),
    "WL001": (
        "Conciliación del saldo de billetera",
        "El saldo guardado de cada billetera es igual a la suma de sus movimientos.",
        "Trate los movimientos como la fuente de verdad: recalcule el saldo y busque el proceso "
        "que lo actualizó sin registrar un movimiento (o al revés).",
    ),
    "WL002": (
        "Saldo de billetera negativo",
        "El saldo de una billetera nunca es negativo, salvo que el sobregiro esté permitido "
        "expresamente.",
        "Verifique el saldo y descuente dentro de una misma transacción, con bloqueo de fila.",
    ),
    "WL003": (
        "Consistencia de movimientos de billetera",
        "Los movimientos pertenecen a una billetera existente y usan su moneda.",
        "Exija una llave foránea de los movimientos a las billeteras y rechace movimientos en "
        "otra moneda que no tengan un registro explícito de conversión.",
    ),
    "WL004": (
        "Registros de billetera duplicados",
        "Los identificadores de billeteras y de sus movimientos son únicos.",
        "Verifique si el movimiento se aplicó dos veces; conserve un registro y agregue una "
        "restricción única.",
    ),
    "AC001": (
        "Ecuación contable",
        "Por moneda: activos + gastos = pasivos + patrimonio + ingresos (en términos de débito y "
        "crédito), y toda cuenta con movimientos tiene un tipo conocido.",
        "Clasifique todas las cuentas y ubique los asientos que rompen la ecuación.",
    ),
    "AC002": (
        "Saldo normal",
        "Las cuentas tienen su saldo normal: activos y gastos no tienen saldo crédito; pasivos, "
        "patrimonio e ingresos no tienen saldo débito (se exceptúan las contracuentas).",
        "Revise la cuenta: un saldo en el lado contrario suele indicar un asiento mal registrado.",
    ),
}

_ACCOUNT_TYPES_ES = {
    "asset": "activo",
    "liability": "pasivo",
    "equity": "patrimonio",
    "income": "ingreso",
    "expense": "gasto",
}
_FIELDS_ES = {
    "amount": "monto",
    "currency": "moneda",
    "status": "estado",
    "account": "cuenta",
}
_SIDES_ES = {"debit": "débito", "credit": "crédito"}

#: Problem texts that appear inside DQ001 and LG003 evidence.
_PROBLEMS_ES: list[tuple[str, str]] = [
    (r"is required", "es obligatorio"),
    (r"must not be empty", "no debe estar vacío"),
    (r"must be a string, got (.+)", r"debe ser texto, se recibió \1"),
    (r"is longer than (\d+) characters", r"tiene más de \1 caracteres"),
    (r"must be a boolean", "debe ser verdadero o falso"),
    (r"must be an ISO 8601 timestamp", "debe ser una fecha y hora ISO 8601"),
    (r"must be a list of strings", "debe ser una lista de textos"),
    (r"must be 'debit' or 'credit'", "debe ser 'debit' o 'credit'"),
    (
        r"cannot be combined with 'debit' or 'credit' amounts",
        "no se puede combinar con montos en 'debit' o 'credit'",
    ),
    (r"contradicts 'debit' and 'credit'", "contradice los montos de 'debit' y 'credit'"),
    (r"is required when '(\w+)' is given", r"es obligatorio cuando se indica '\1'"),
    (r"record is not an object", "el registro no es un objeto"),
    (r"boolean is not a monetary amount", "un valor lógico no es un monto"),
    (
        r"binary floating point is not allowed for money; use a decimal string",
        "no se permite punto flotante binario para dinero; use un decimal en texto",
    ),
    (r"amount must be finite", "el monto debe ser finito"),
    (r"amount has more than (\d+) digits", r"el monto tiene más de \1 dígitos"),
    (
        r"amount must be a plain decimal string like '123\.45'",
        "el monto debe ser un decimal simple como '123.45'",
    ),
    (r"unsupported amount type: (.+)", r"tipo de monto no admitido: \1"),
    (r"negative amount", "monto negativo"),
    (r"both debit and credit are non-zero", "débito y crédito son distintos de cero a la vez"),
    (r"both debit and credit are zero", "débito y crédito son cero a la vez"),
]


def _problem(text: str) -> str:
    for pattern, spanish in _PROBLEMS_ES:
        match = re.fullmatch(pattern, text)
        if match:
            return match.expand(spanish)
    return text


def _present(value: object) -> str:
    return "presente" if value else "ausente"


def _cycle(e: Mapping[str, Any]) -> str:
    return " -> ".join([*e["cycle"], e["cycle"][0]])


def _amount_problem(subject: str, e: Mapping[str, Any]) -> str:
    if "value" in e:
        return f"{subject}: monto inválido en el campo '{e['field']}': {e['value']}"
    return f"{subject}: falta el monto en el campo '{e['field']}'"


def _dq001(e: Mapping[str, Any], _: str) -> str:
    label = e["record_id"] if e["record_id"] is not None else f"#{e['index']}"
    return f"{e['collection']}, registro {label}: campo '{e['field']}': {_problem(e['problem'])}."


def _lg004(e: Mapping[str, Any], _: str) -> str:
    if "missing_account" in e:
        return (
            f"La línea {e['posting_id']} usa la cuenta {e['missing_account']}, que no está en el "
            "plan de cuentas."
        )
    return f"La línea {e['posting_id']} apunta al asiento {e['missing_entry_id']}, que no existe."


def _precision(subject: str, e: Mapping[str, Any]) -> str:
    if "amount" not in e:
        return f"{subject} usa un código de moneda no válido: {e['currency']!r}."
    side = f" {_SIDES_ES[e['side']]}" if "side" in e else ""
    return (
        f"{subject}{side} {e['amount']} tiene {e['decimal_places']} decimal(es); "
        f"{e['currency']} permite {e['allowed_decimal_places']}."
    )


def _lg006(e: Mapping[str, Any], _: str) -> str:
    entry = e["entry_id"]
    if "cycle" in e:
        return f"Hay asientos que se reversan entre sí en un ciclo: {_cycle(e)}."
    if "reversed_by" in e:
        return f"El asiento {entry} fue reversado {len(e['reversed_by'])} veces."
    if "mismatches" in e:
        return (
            f"El asiento {entry} no refleja el asiento {e['reverses']} "
            f"({len(e['mismatches'])} diferencia(s) por cuenta y moneda)."
        )
    if e["reverses"] == entry:
        return f"El asiento {entry} dice reversarse a sí mismo."
    return f"El asiento {entry} reversa el asiento {e['reverses']}, que no existe."


def _lg008(e: Mapping[str, Any], _: str) -> str:
    times = e["occurrences"]
    if e["collection"] == "entries":
        return f"El identificador de asiento {e['entry_id']} aparece {times} veces."
    if e["collection"] == "accounts":
        conflict = " con tipos contradictorios" if e["conflicting"] else ""
        return f"La cuenta {e['account']} está definida {times} veces{conflict}."
    content = "idéntico" if e["identical"] else "distinto"
    return (
        f"La línea {e['posting_id']} aparece {times} veces en el asiento {e['entry_id']} con "
        f"contenido {content}."
    )


def _tg002(e: Mapping[str, Any], _: str) -> str:
    key, count = e["idempotency_key"], len(e["transaction_ids"])
    if e["kind"] == "payload_conflict":
        return (
            f"La clave de idempotencia {key} se reutilizó en {count} transacciones con contenido "
            "distinto."
        )
    return (
        f"La clave de idempotencia {key} produjo {count} transacciones con el mismo contenido: la "
        "solicitud se ejecutó más de una vez."
    )


def _tg003(e: Mapping[str, Any], _: str) -> str:
    if "identifiers" in e:
        return (
            f"Los identificadores {e['identifiers']} solo difieren en mayúsculas, espacios o forma "
            "Unicode y pueden ser la misma transacción."
        )
    tx = e["transaction_id"]
    if "cycle" in e:
        return f"Hay transacciones que son padre una de otra en un ciclo: {_cycle(e)}."
    if "problem" in e:
        return (
            f"El identificador de transacción {tx!r} tiene espacios en los extremos o caracteres "
            "de control."
        )
    if "missing_parent_id" in e:
        return (
            f"La transacción {tx} apunta a la transacción padre {e['missing_parent_id']}, que no "
            "existe."
        )
    if "field" in e:
        return (
            f"La transacción {tx} tiene {_FIELDS_ES[e['field']]} {e['value']}, pero su padre "
            f"{e['parent_id']} tiene {e['parent_value']}."
        )
    return f"La transacción {tx} es su propio padre."


def _tg004(e: Mapping[str, Any], _: str) -> str:
    tx = e["transaction_id"]
    if "parent_status" in e:
        return (
            f"El reembolso {tx} apunta a {e['parent_id']}, cuyo estado {e['parent_status']!r} no "
            "se puede reembolsar."
        )
    if "known" in e:
        return f"La transacción {tx} tiene un estado desconocido: {e['status']!r}."
    if "to" in e:
        return f"La transacción {tx} pasó de {e['from']!r} a {e['to']!r}, y eso no está permitido."
    if "status" in e:
        return (
            f"La transacción {tx} tiene estado {e['status']!r}, pero su historial termina en "
            f"{e['history'][-1]!r}."
        )
    return f"La transacción {tx} comienza en {e['history'][0]!r}, que no es un estado inicial."


def _duration(seconds: float) -> str:
    days, rest = divmod(int(seconds), 86_400)
    hours, rest = divmod(rest, 3600)
    clock = f"{hours}:{rest // 60:02}:{rest % 60:02}"
    return f"{days} día(s) {clock}" if days else clock


def _tg005(e: Mapping[str, Any], _: str) -> str:
    tx = e["transaction_id"]
    if "missing_fields" in e:
        names = ", ".join(_FIELDS_ES[name] for name in e["missing_fields"])
        return f"A la transacción {tx} le falta: {names}."
    if "as_of" in e:
        age = datetime.fromisoformat(e["as_of"]) - datetime.fromisoformat(e["created_at"])
        return (
            f"La transacción {tx} lleva {_duration(age.total_seconds())} en estado "
            f"{e['status']!r}, más que {_duration(e['max_in_flight_seconds'])}."
        )
    return f"La transacción {tx} tiene un monto no positivo: {e['amount']}."


def _tg006(e: Mapping[str, Any], _: str) -> str:
    if "problem" in e:
        problem = (
            "no indica qué transacción reembolsa"
            if e["problem"] == "parent_not_stated"
            else f"reembolsa {e['parent_id']}, que no existe"
        )
        return (
            f"El reembolso {e['refund_id']} {problem}, así que no se puede comparar con el monto "
            "original."
        )
    tx = e["transaction_id"]
    if "refund_currencies" in e:
        return (
            f"Los reembolsos de {tx} usan una moneda distinta de su {e['currency']}, así que no "
            "se pueden comparar con su monto."
        )
    return f"Los reembolsos de {tx} suman {e['refunded']}, más que su monto {e['amount']}."


def _ln001(e: Mapping[str, Any], subject: str) -> str:
    if "field" in e:
        return _amount_problem(subject, e)
    allocated = f"{e['principal']} + {e['interest']} + {e['fees']}"
    return (
        f"El pago {e['payment_id']} de {e['amount']} no está bien aplicado: {allocated} deja una "
        f"diferencia de {e['difference']}"
    )


def _ln002(e: Mapping[str, Any], subject: str) -> str:
    if "field" in e:
        return _amount_problem(subject, e)
    loan, expected = e["loan_id"], e["expected_outstanding"]
    if "reported_outstanding" in e:
        return (
            f"El préstamo {loan} informa un saldo de {e['reported_outstanding']}, pero los pagos "
            f"indican {expected}"
        )
    if "status" in e:
        return f"El préstamo {loan} está cerrado con saldo de capital {expected}"
    return f"El préstamo {loan} tiene un pago en exceso de {expected.removeprefix('-')}"


def _duplicate(e: Mapping[str, Any], _: str) -> str:
    return f"El identificador {e['id']} aparece {e['occurrences']} veces en {e['table']}"


def _wl001(e: Mapping[str, Any], subject: str) -> str:
    if "field" in e:
        return _amount_problem(subject, e)
    return (
        f"El saldo {e['stored_balance']} de la billetera {e['wallet_id']} es distinto del total "
        f"de sus movimientos, {e['movements_total']}"
    )


def _wl002(e: Mapping[str, Any], subject: str) -> str:
    if "field" in e:
        return _amount_problem(subject, e)
    return f"La billetera {e['wallet_id']} tiene saldo negativo: {e['balance']}"


def _wl003(e: Mapping[str, Any], _: str) -> str:
    if "movement_currency" in e:
        return (
            f"El movimiento {e['movement_id']} está en {e['movement_currency']}, pero la "
            f"billetera {e['wallet_id']} está en {e['wallet_currency']}"
        )
    return f"El movimiento {e['movement_id']} apunta a una billetera desconocida: {e['wallet_id']}"


def _ac001(e: Mapping[str, Any], _: str) -> str:
    if "account" in e:
        return f"La cuenta {e['account']} tiene movimientos, pero no un tipo válido"
    return (
        f"La ecuación contable no se cumple en {e['currency']}: {e['assets_plus_expenses']} != "
        f"{e['liabilities_equity_income']}"
    )


def _ac002(e: Mapping[str, Any], _: str) -> str:
    net = e["net_debit_minus_credit"]
    side = "crédito" if net.startswith("-") else "débito"
    return (
        f"La cuenta de {_ACCOUNT_TYPES_ES[e['type']]} {e['account']} tiene un saldo {side} neto "
        f"de {net.removeprefix('-')} {e['currency']}"
    )


_MESSAGES_ES: dict[str, Callable[[Mapping[str, Any], str], str]] = {
    "DQ001": _dq001,
    "LG001": lambda e, _: (
        f"El asiento {e['entry_id']} no es de partida doble: {e['posting_count']} línea(s), lado "
        f"débito {_present(e['has_debit'])}, lado crédito {_present(e['has_credit'])}."
    ),
    "LG002": lambda e, _: (
        f"El asiento {e['entry_id']} está descuadrado en {e['currency']}: débitos "
        f"{e['total_debit']}, créditos {e['total_credit']}."
    ),
    "LG003": lambda e, _: (
        f"Línea {e['posting_id']} del asiento {e['entry_id']}: "
        f"{'; '.join(_problem(p) for p in e['problems'])}."
    ),
    "LG004": _lg004,
    "LG005": lambda e, _: _precision(f"La línea {e['posting_id']}", e),
    "LG006": _lg006,
    "LG007": lambda e, _: (
        f"El libro no cuadra en {e['currency']}: débitos {e['total_debit']}, créditos "
        f"{e['total_credit']}."
    ),
    "LG008": _lg008,
    "TG001": lambda e, _: (
        f"El identificador de transacción {e['transaction_id']} aparece {e['occurrences']} veces "
        f"con contenido {'idéntico' if e['identical_payloads'] else 'distinto'}."
    ),
    "TG002": _tg002,
    "TG003": _tg003,
    "TG004": _tg004,
    "TG005": _tg005,
    "TG006": _tg006,
    "TG007": lambda e, _: _precision(
        f"La transacción {e['transaction_id']}" + (" con monto" if "amount" in e else ""), e
    ),
    "LN001": _ln001,
    "LN002": _ln002,
    "LN003": lambda e, _: (
        f"El pago {e['payment_id']} apunta a un préstamo desconocido: {e['loan_id']}"
    ),
    "LN004": _duplicate,
    "WL001": _wl001,
    "WL002": _wl002,
    "WL003": _wl003,
    "WL004": _duplicate,
    "AC001": _ac001,
    "AC002": _ac002,
}


@cache
def _built_in() -> dict[str, dict[str, str]]:
    from openfinguard.registry import default_rules  # noqa: PLC0415 - registry imports the rules

    return {rule.id: rule.describe() for rule in default_rules()}


def _is_built_in(rule_id: str, field: str, text: str) -> bool:
    """A custom rule may reuse a built-in id: translate only the text we know."""
    return _built_in().get(rule_id, {}).get(field) == text


def localize(finding: Finding, lang: str) -> tuple[str, str]:
    """(message, recommendation) of ``finding`` in ``lang``; the original if untranslated."""
    if lang == "en" or not _is_built_in(finding.rule_id, "recommendation", finding.recommendation):
        return finding.message, finding.recommendation
    recommendation = _RULES_ES[finding.rule_id][2]
    try:
        message = _MESSAGES_ES[finding.rule_id](finding.evidence, finding.subject)
    except (KeyError, IndexError, TypeError, ValueError, AttributeError):
        message = finding.message  # evidence of an unexpected shape: keep the original
    return message, recommendation


def localize_rule(rule: Mapping[str, str], lang: str) -> dict[str, str]:
    """``Rule.describe()`` with name, description and recommendation in ``lang``."""
    if lang == "en" or not _is_built_in(rule["id"], "description", rule["description"]):
        return dict(rule)
    name, description, recommendation = _RULES_ES[rule["id"]]
    return {
        **rule,
        "name": name,
        "description": description,
        "recommendation": recommendation,
    }
