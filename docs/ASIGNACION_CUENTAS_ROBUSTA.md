# Asignacion de codigos y clasificacion: reglas vigentes

Esta referencia describe los controles implementados en el backend y el formulario.
El catalogo corregido v2.0 ya esta aplicado a los seeds. La ronda 006 prepara
el traslado de ISR retenido de `2.1.04.04` a `2.1.03.02`, y la realineacion 007
actualiza clasificaciones una vez al inicializar una base existente. Se conservan
ids e importes; reiniciar despues no vuelve a aplicar esa realineacion.
La clasificacion depende del catalogo guardado; el nombre no
se interpreta automaticamente para decidir el significado economico.

## Identidad y ubicacion

- Las raices son 1 Activos, 2 Pasivos, 3 Patrimonio, 4 Ingresos, 5 Costos y 6 Gastos.
- Las cuentas nuevas con saldo requieren cuatro segmentos; los tres ultimos van
  de 1 a 99. Los dos ultimos se guardan con dos cifras. No existe un quinto nivel.
- Los agrupadores nuevos de dos o tres segmentos se crean desde Crear grupo.
  No reciben saldos. Las cuentas historicas cortas siguen disponibles.
- Se normaliza antes de buscar duplicados: `1.01.2.5` identifica `1.1.02.05`.
- Todos los antecesores deben existir y estar activos. El padre debe admitir
  subcuentas o convertirse expresamente en general, conservando su saldo.
- Un codigo usado en migraciones, codigos anteriores o auditoria queda reservado
  cuando se libera. No se sugiere, no se ofrece como hueco y no admite otra alta.
  Los codigos historicos ya ocupados conservan su identidad actual.
- La sugerencia sigue al mayor numero ocupado o reservado. Si llega a 99, solo
  se ofrecen huecos que nunca estuvieron reservados en el historial disponible.
- El codigo de una cuenta no puede cambiarse enviando un campo ignorado al
  endpoint de edicion. Una recodificacion requiere una migracion de identidad.

## Propuesta y ambiguedad

El rubro se hereda de un antecesor confirmado y sin revision pendiente. Si no
existe, se busca una familia homogenea confirmada. Una familia mixta o un grupo
personalizado sin informacion suficiente puede requerir elegir el rubro.

El flujo puede venir de un padre confiable, una familia homogenea o etiquetas
coherentes. Cuando hay varios tratamientos en la familia, no se elige el flujo
predeterminado en silencio: hay que seleccionar uno o identificar el concepto
mediante etiquetas que determinen un unico tratamiento. Al elegir otro rubro
con varias opciones de flujo tambien se exige resolver esa decision.
Un padre pendiente tampoco determina el flujo de su hija por un valor
predeterminado: hay que indicarlo o resolverlo con etiquetas coherentes.

Las etiquetas se contrastan como conjunto. Su orden no decide cual gana.
Al cambiar etiquetas, el formulario conserva el flujo si sigue siendo compatible;
si queda una sola opcion, la selecciona. Si hay conflicto, pide corregir las etiquetas.

## Coherencia financiera

El servidor valida las mismas opciones que entrega al formulario:

| Control | Ejemplo |
|---|---|
| Raiz compatible con rubro | Un activo no puede ser un gasto |
| Rubro compatible con flujo | Un gasto no se trata como variacion de capital de trabajo |
| Etiqueta compatible con rubro | `inventario` no puede identificar proveedores |
| Etiqueta compatible con flujo | `caja` requiere conciliacion de efectivo |
| Efectivo reconocido por las formulas | Conciliacion de efectivo exige la etiqueta `caja`; no se permite quitarla y perder dinero de la conciliacion |
| Conceptos excluyentes | `caja` e `inventario` no se mezclan en la misma cuenta |
| Naturaleza y contracuenta coherentes | Devoluciones sobre ventas requieren contracuenta |
| Ajustes no monetarios reconocidos | `depreciacion_amortizacion` propone ajuste no monetario |
| Dividendos sin doble efecto | Los decretados no se convierten en una entrada de financiamiento |

La matriz exacta esta en `backend/app/engine/account_rules.py`: `TAG_BUCKETS`,
`TAG_FLOWS`, `EXCLUSIVE_TAGS` y `CASHFLOWS_BY_BUCKET`. Las reglas se aplican al
crear y al editar. La interfaz filtra opciones, pero el backend valida tambien
las peticiones directas y rechaza campos desconocidos.

## Revision y cambios mientras se llena el formulario

Una cuenta pendiente de revision no transmite certeza a sus hijas. La propuesta
explica los motivos y conserva las notas condicionales disponibles. Una
contracuenta heredada y una propuesta basada solo en una regla general tambien
requieren revision.

El formulario pide revisar rubro, flujo, naturaleza y etiquetas en esos casos.
Si la API crea sin esa revision expresa (`classification_reviewed: false`), la
cuenta queda con `needs_review: true` y `mapping_confirmed: false`; no se confirma
solo porque tenga campos llenos. Marcar revision expresa no permite eludir
ninguna incompatibilidad financiera.

La vista previa devuelve un token de su contenido. El formulario lo envia al
guardar. Si cambia la propuesta durante la edicion, el servidor rechaza el alta
y el formulario carga otra propuesta para revisar. Las peticiones directas sin
token se validan contra el catalogo actual, sin una vista previa garantizada.

Las altas y cambios de jerarquia mantienen los bloqueos transaccionales y la
restriccion unica del codigo. La sugerencia no reserva por si misma un numero;
si otra alta lo ocupa primero, el servidor rechaza el duplicado.
La auditoria del alta conserva la clasificacion resuelta, su origen y si hubo
revision expresa, ademas del codigo y nombre.

## Ejemplos comprobados

| Entrada | Resultado |
|---|---|
| `1.1.02.05`, cuenta bancaria, codigo libre | Hereda caja y conciliacion de efectivo |
| Eliminar esa cuenta sin historial | `.05` queda reservado; se propone `.06` |
| `2.1.01.98` con etiqueta `inventario` | Rechazo sin convertir al padre ni agregar saldos |
| `2.1.02.98`, familia mixta, sin indicar flujo ni etiqueta | Exige elegir el tratamiento |
| Misma cuenta con etiqueta `dividendos_por_pagar` | Puede deducir Financiamiento |
| Gasto con `depreciacion_amortizacion` | Deduce Ajuste no monetario |
| Hija de un padre con mapeo pendiente, sin revision expresa | Conserva revision pendiente y notas |
| Cambiar la propuesta despues de verla | Se rechaza el token anterior |

Los ejemplos dependen de que los codigos esten libres. La comprobacion ejecutable
esta en `backend/tests/test_account_assignment_robustness.py`, junto con las
pruebas existentes de reglas, API, jerarquia y resultados financieros.

Para ejecutar los datos y expectativas del documento vigente, sus 480 casos y las
172,032 combinaciones, desde la raiz del proyecto:

```powershell
.\.venv\Scripts\python.exe scripts/verify_documented_accounts.py --full
```

El resultado queda en [RESULTADOS_CASOS_CLASIFICACION.md](RESULTADOS_CASOS_CLASIFICACION.md)
y en su JSON de detalle. Las pruebas negativas de formato se distinguen de las
matrices financieras, que usan codigos de cuatro segmentos y padres temporales
preparados solo en SQLite. Las regresiones
actuales de esos casos estan en `backend/tests/test_documented_account_cases.py`.

La coherencia tecnica no demuestra que el usuario eligio el concepto correcto.
Una cuenta llamada Gasto de electricidad bajo un codigo de inventario puede
seguir siendo una ubicacion economica incorrecta: el nombre no es una prueba.

El documento de casos ya contiene resultados esperados actuales: los rechazos
intencionales se identifican como pruebas negativas y explican como corregir
la entrada. F20 evita duplicar el detalle incluido en el padre. Los totales de
combinaciones se recalculan con cada ejecucion completa del verificador.
