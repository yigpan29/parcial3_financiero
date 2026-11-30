# Cómo funciona la codificación de cuentas

Referencia vigente del formulario. La explicacion completa esta en
[GUIA_CLASIFICACION_CUENTAS.md](GUIA_CLASIFICACION_CUENTAS.md) y los ejemplos
verificables en [CASOS_PRUEBA_CLASIFICACION_CUENTAS.md](CASOS_PRUEBA_CLASIFICACION_CUENTAS.md).

## Estructura del código

El código identifica una ubicación en el catálogo. Tiene segmentos separados por puntos; no son cuatro dígitos individuales. Por ejemplo, `1.4.01.02` tiene cuatro segmentos y representa una subcuenta dentro de `1.4.01`.

| Campo | Qué representa | Valores para altas nuevas |
| --- | --- | --- |
| 1. Tipo | La familia contable principal | 1 Activos; 2 Pasivos; 3 Capital/Patrimonio; 4 Ingresos; 5 Costos; 6 Gastos |
| 2. Grupo | Una agrupación dentro del tipo | 1 a 99 |
| 3. Cuenta principal | El padre de las subcuentas | 1 a 99 |
| 4. Subcuenta | La cuenta nueva que recibirá saldo | 1 a 99 |

Los dos últimos segmentos se guardan con dos cifras (`01`, `02`, etc.). El segundo puede tener una o dos cifras. `00` no es válido en nuevas altas. El sistema normaliza el código antes de buscar duplicados: escribir ceros adicionales no permite crear otra identidad para la misma cuenta.

Los nombres de los grupos y cuentas principales explican qué significa cada tramo en esa empresa. Un mismo número de grupo puede tener distinto significado bajo otra raíz. El nombre nuevo no modifica el significado de las raíces 1 a 6 ni cambia por sí solo las reglas de los reportes.

## Crear una cuenta que recibirá saldo

1. Abre la creación de una cuenta y elige primero su tipo.
2. Elige un grupo existente y una cuenta principal de ese grupo. El formulario muestra sus códigos y nombres.
3. El sistema propone el siguiente número de subcuenta. Los cuatro segmentos aparecen en cuatro campos separados y puedes editarlos.
4. Escribe el nombre de la cuenta y revisa su ubicación, rubro, naturaleza y tratamiento de flujo.
5. Crea la cuenta y agrégala al período. Se agrega sin saldo inicial; el importe se captura después.

La sugerencia toma el siguiente numero posterior al mayor ocupado o reservado por el historial. No rellena huecos automaticamente. Si llega a 99, ofrece los huecos que no esten reservados. Los codigos eliminados o migrados no se reutilizan en nuevas altas. No se permite un quinto nivel. Cambiar un segmento superior limpia los inferiores para evitar conservar una combinacion de otra rama.

La cuenta principal y todos sus ancestros deben existir y estar activos. El sistema no crea padres por detrás ni renumera cuentas anteriores.

## Crear un grupo o una cuenta principal

En **Crear grupo o cuenta principal**, elige el nivel, el padre, el código sugerido o editado y el nombre que explica su significado.

- Un grupo nuevo tiene dos segmentos, por ejemplo `1.4`.
- Una cuenta principal nueva tiene tres segmentos, por ejemplo `1.4.01`.
- Ambos se crean como agrupadores puros: admiten hijos y no reciben saldos, no se agregan al período y no imponen un rubro financiero a toda su familia.

El código debe corresponder al padre seleccionado. Tras guardar, el nuevo padre aparece en las opciones y queda seleccionado en el formulario de subcuentas. Así se puede construir expresamente `1.4` → `1.4.01` → `1.4.01.01`.

## Cuentas históricas y conversión del padre

Las cuentas del catálogo original con dos o tres segmentos que ya reciben saldo conservan su identidad e importes. Se pueden seleccionar y agregar al período sin inventar una subcuenta para capturarlas.

Si un padre existente es una cuenta específica que no admite hijos, el formulario exige marcar expresamente la habilitación de subcuentas. Se convierte en cuenta general y conserva su saldo directo. El alcance de ese saldo queda por determinar para que se revise si representa saldo propio o incluye sus detalles. Crear hijos no debe duplicar un total ya incluido en el padre.

## Rubro, naturaleza y flujo

El código ubica la cuenta, pero no siempre determina toda su clasificación financiera. El sistema aprovecha la clasificación del padre y una familia concluyente. Cuando la familia usa varios rubros, o cuando los padres personalizados nuevos todavía no tienen una clasificación concluyente, exige elegir un rubro compatible con la raíz. No confirma una suposición sólo porque la rama esté vacía. En la raíz 5 existe un único rubro permitido, costo de ventas, y puede deducirlo.

La ubicación automática muestra la naturaleza propuesta y si la cuenta es una contracuenta. Como regla normal, activos, costos y gastos son deudores; pasivos, patrimonio e ingresos son acreedores. La propuesta puede recoger la naturaleza de la familia. La opción de contracuenta invierte la naturaleza y ambos valores se validan juntos.

El tratamiento de flujo se calcula automáticamente según la clasificación y se puede ajustar dentro de las combinaciones permitidas. El formulario recibe esa matriz del servidor, que también la valida al guardar. Al cambiar el rubro se limpian el flujo y las etiquetas anteriores para resolverlos de nuevo.

Si la familia contiene varios flujos, el padre esta pendiente o el nuevo rubro
admite varias opciones sin una deduccion concluyente, se pide elegir el flujo.
Las etiquetas se validan juntas; su orden no hace prevalecer una incompatible.
Conciliacion de efectivo requiere la etiqueta caja. Las propuestas de
contracuenta o con condiciones pendientes requieren revisar la clasificacion.

| Rubro | Tratamientos de flujo permitidos |
| --- | --- |
| Activo corriente | Operación, inversión, conciliación de efectivo, sin flujo propio |
| Activo fijo | Inversión, sin flujo propio |
| Otros activos | Operación, inversión, sin flujo propio |
| Pasivo corriente o a largo plazo | Operación, financiamiento, sin flujo propio |
| Patrimonio | Financiamiento, cierre sin flujo directo, sin flujo propio |
| Cierre de patrimonio | Cierre sin flujo directo, sin flujo propio |
| Ingresos operativos, no operativos y contraingresos | Integra la utilidad neta |
| Costos, gastos e impuesto sobre la renta | Integra la utilidad neta, ajuste no monetario |

Un gasto que integra la utilidad neta no se trata como una variación de capital de trabajo: esa combinación se rechaza para evitar anular o duplicar su efecto. Un ajuste no monetario debe corresponder al hecho contable real.

## Controles al guardar

Se rechazan códigos duplicados, niveles inválidos, padres inexistentes o inactivos y combinaciones financieras incompatibles. La creación de grupos no importa ni modifica saldos. Las conversiones del padre y el alta se guardan juntas: si falla el alta, se revierte la conversión. Las altas y los cambios de la jerarquía se coordinan para que dos operaciones simultáneas no dejen un hijo bajo un padre que dejó de admitirlo.

Tambien se rechazan codigos reservados y etiquetas incompatibles con rubro,
flujo o naturaleza. Si la propuesta cambia durante la edicion, el formulario
carga otra para revisar antes de guardar. Una casilla de revision no permite
eludir estos controles. Una hoja de cuatro segmentos no puede habilitar hijos.

## Decisiones del planteamiento que aún puede cambiar el usuario

El diseño actual exige cuatro segmentos para toda cuenta nueva con saldo y usa los niveles nuevos de dos y tres segmentos sólo para agrupar. Si se quiere crear nuevas cuentas con saldo en niveles intermedios, eso sería un cambio explícito de esta regla y requeriría revisar el alcance de los totales y detalles. Los códigos originales cortos ya existentes no necesitan ese cambio.

También conviene acordar nombres de grupos y cuentas principales que expliquen el negocio, y revisar el rubro y el alcance de los saldos generales. Elegir un número libre organiza el catálogo; no sustituye esa revisión contable.
