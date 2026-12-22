# Referencia de reglas

[English](rules.md)

Generado con `openfinguard rules --lang es --format markdown`. La severidad es la predeterminada;
algunas reglas la bajan en casos concretos (por ejemplo, `TG005` informa las transacciones
estancadas como `medium`).

Los identificadores son estables: una regla conserva el suyo entre versiones y los retirados no
se reutilizan.

| Regla | Módulo | Severidad | Nombre | Qué revisa |
|---|---|---|---|---|
| DQ001 | Core | high | Registro ilegible | Todos los registros de entrada se pueden leer: tienen los campos obligatorios y sus montos son decimales exactos. Los que no cumplen se excluyen de las demás revisiones y se informan aquí. |
| LG001 | LedgerGuard | high | Partida doble | Todo asiento contable necesita al menos una línea débito y una línea crédito (mínimo dos líneas). |
| LG002 | LedgerGuard | critical | Asiento cuadrado | En cada asiento, el total de débitos es igual al total de créditos en cada moneda. |
| LG003 | LedgerGuard | high | Lado de la línea | Cada línea es débito o crédito: exactamente un lado es positivo, el otro es cero y ningún monto es negativo. |
| LG004 | LedgerGuard | high | Movimientos huérfanos | Toda línea pertenece a un asiento existente y a una cuenta del plan de cuentas (cada revisión se hace solo cuando se entregan esos datos de referencia). |
| LG005 | LedgerGuard | medium | Precisión monetaria | Los montos usan un código de moneda ISO 4217 válido y no tienen más decimales de los que permite la moneda (por ejemplo, 2 en USD, 0 en JPY, 3 en KWD). |
| LG006 | LedgerGuard | high | Consistencia de reversiones | Una reversión apunta a otro asiento existente, lo reversa una sola vez, lo refleja con exactitud (mismas cuentas y monedas con débitos y créditos invertidos) y las cadenas de reversiones nunca forman un ciclo. |
| LG007 | LedgerGuard | critical | Balance de comprobación | En todo el libro, el total de débitos es igual al total de créditos en cada moneda. |
| LG008 | LedgerGuard | critical | Registros contables duplicados | Los identificadores de asiento son únicos, los de línea son únicos dentro de su asiento y el plan de cuentas define cada cuenta y moneda una sola vez y sin contradicciones. |
| TG001 | TransactionGuard | critical | Transacción duplicada | Los identificadores de transacción son únicos. |
| TG002 | TransactionGuard | critical | Clave de idempotencia | Una clave de idempotencia corresponde a una sola transacción. Una clave reutilizada con otro contenido es un conflicto; una clave que produjo varias transacciones con el mismo contenido indica que un reintento se ejecutó más de una vez. |
| TG003 | TransactionGuard | high | Consistencia de identificadores | Los identificadores están limpios (sin espacios en los extremos ni caracteres de control), no coinciden entre sí al normalizar mayúsculas y Unicode, y las referencias al padre apuntan a una transacción existente con la misma moneda y cuenta, sin ciclos. |
| TG004 | TransactionGuard | high | Estados compatibles | Los estados pertenecen a la máquina de estados, los historiales solo usan transiciones permitidas y terminan en el estado actual, y los reembolsos solo apuntan a pagos reembolsables. |
| TG005 | TransactionGuard | high | Transacción incompleta | Las transacciones tienen monto, moneda, estado y cuenta; los montos son positivos y, cuando se indica una fecha de corte, nada permanece en curso más tiempo del permitido. |
| TG006 | TransactionGuard | critical | Límite de reembolso | Los reembolsos de un pago (sin contar los fallidos o cancelados) usan su moneda y nunca superan su monto. Un reembolso cuyo pago original se desconoce no se puede verificar y se informa con severidad media. |
| TG007 | TransactionGuard | medium | Formato monetario de la transacción | Las transacciones usan un código de moneda ISO 4217 válido y no tienen más decimales de los que permite la moneda (la misma revisión que LG005 hace sobre las líneas contables). |
| LN001 | InvariantGuard | high | Aplicación del pago | Cada pago de préstamo está aplicado por completo: capital + intereses + cargos = monto. |
| LN002 | InvariantGuard | critical | Saldo de capital | Saldo de capital = capital original - capital pagado; nunca es negativo, coincide con el saldo informado y es cero en préstamos cerrados. |
| LN003 | InvariantGuard | high | Pago de préstamo huérfano | Todo pago pertenece a un préstamo existente. |
| LN004 | InvariantGuard | critical | Registros de préstamo duplicados | Los identificadores de préstamos y de sus pagos son únicos. |
| WL001 | InvariantGuard | critical | Conciliación del saldo de billetera | El saldo guardado de cada billetera es igual a la suma de sus movimientos. |
| WL002 | InvariantGuard | high | Saldo de billetera negativo | El saldo de una billetera nunca es negativo, salvo que el sobregiro esté permitido expresamente. |
| WL003 | InvariantGuard | high | Consistencia de movimientos de billetera | Los movimientos pertenecen a una billetera existente y usan su moneda. |
| WL004 | InvariantGuard | critical | Registros de billetera duplicados | Los identificadores de billeteras y de sus movimientos son únicos. |
| AC001 | InvariantGuard | critical | Ecuación contable | Por moneda: activos + gastos = pasivos + patrimonio + ingresos (en términos de débito y crédito), y toda cuenta con movimientos tiene un tipo conocido. |
| AC002 | InvariantGuard | medium | Saldo normal | Las cuentas tienen su saldo normal: activos y gastos no tienen saldo crédito; pasivos, patrimonio e ingresos no tienen saldo débito (se exceptúan las contracuentas). |
