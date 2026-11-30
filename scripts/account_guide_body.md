# Guia detallada de clasificacion de cuentas

La comprobacion adicional con PostgreSQL real y Chromium esta documentada en [VERIFICACION_POSTGRES_NAVEGADOR.md](VERIFICACION_POSTGRES_NAVEGADOR.md).

Esta guia describe la implementacion actual y el catalogo corregido v2.0 aplicado a los seeds. Explica como se asigna un codigo, que se propone automaticamente, que se valida y que necesita revision del usuario. Los anexos muestran las 192 cuentas y las restricciones de sus etiquetas.

Para las pruebas concretas consulte [CASOS_PRUEBA_CLASIFICACION_CUENTAS.md](CASOS_PRUEBA_CLASIFICACION_CUENTAS.md). Para comprobar su ejecucion consulte [RESULTADOS_CASOS_CLASIFICACION.md](RESULTADOS_CASOS_CLASIFICACION.md). Las reglas resumidas estan en [ASIGNACION_CUENTAS_ROBUSTA.md](ASIGNACION_CUENTAS_ROBUSTA.md).

La clasificacion se obtiene del codigo, del catalogo y de las opciones elegidas. **El sistema no interpreta el significado del nombre.** Una ficha tecnicamente coherente puede estar mal ubicada si el usuario eligio un concepto incorrecto.

## 1. Cuenta, saldo y movimiento

Una cuenta identifica un concepto: dinero en un banco, inventario, deuda, ventas o gasto. Su ficha contiene codigo, nombre, naturaleza, rubro, tratamiento de flujo y etiquetas.

| Concepto | Que representa | Ejemplo |
|---|---|---|
| Cuenta | El concepto que se clasifica | Inventario de equipos |
| Saldo | Cuanto corresponde a ese concepto al cierre | Inventario de 1,500 |
| Variacion | Diferencia entre dos saldos | Pasar de 1,000 a 1,500: aumento de 500 |
| Movimiento | Un hecho ocurrido durante el periodo | Compra de 600, pagada o pendiente de pago |
| Periodo | El ejercicio analizado | 2025 |

Crear una cuenta no registra por si mismo una compra, un cobro ni una utilidad. Agregarla al periodo crea una fila sin saldo inicial; despues se capturan los importes. Un saldo final tampoco explica por si solo todos los movimientos del ejercicio.

## 2. Las seis familias y los reportes

| Raiz | Familia | Rubros que puede usar | Reporte principal |
|---|---|---|---|
| 1 | Activos | Activos circulantes, activos fijos, otros activos | Balance |
| 2 | Pasivos | Pasivos circulantes, pasivos a largo plazo | Balance |
| 3 | Patrimonio | Capital contable, movimientos de cierre del patrimonio | Balance y cierre |
| 4 | Ingresos | Ingresos operativos, devoluciones y descuentos, ingresos no operativos | Resultados |
| 5 | Costos | Costo de ventas | Resultados |
| 6 | Gastos | Gastos de operacion, gastos y perdidas no operativos, ISR | Resultados |

Una cuenta no elige exclusivamente entre Balance y Flujo. Inventario aparece con su saldo en Balance y su variacion participa en Operacion. Ventas participa en Resultados y llega al flujo indirecto mediante la utilidad neta.

El rubro decide donde se presenta una cuenta. El tratamiento de flujo decide como se utiliza al explicar el efectivo. Las etiquetas permiten reconocer conceptos que necesitan formulas particulares. Son instrucciones diferentes.

## 3. Como se interpreta el codigo

Ejemplo: `1.1.05.04` identifica una subcuenta dentro del grupo de inventarios.

| Segmento | Significado | Valores para altas nuevas |
|---|---|---|
| 1 | Tipo o familia | 1 a 6 |
| 2 | Grupo dentro de la familia | 1 a 99 |
| 3 | Cuenta principal | 1 a 99 |
| 4 | Subcuenta nueva que recibe saldo | 1 a 99 |

Los dos ultimos segmentos se guardan con dos cifras. `1.01.5.4` y `1.1.05.04` identifican la misma ubicacion despues de normalizarse. No se admite `00` en altas nuevas ni un quinto nivel.

El ultimo numero solo distingue un elemento de sus hermanos. No significa por si mismo Operacion, Inversion, suma o resta.

| Accion | Codigo nuevo permitido | Recibe saldo |
|---|---|---|
| Crear grupo | Dos segmentos, como `1.4` | No |
| Crear cuenta principal agrupadora | Tres segmentos, como `1.4.01` | No |
| Crear cuenta con saldo | Cuatro segmentos, como `1.4.01.01` | Si |
| Seleccionar cuenta historica | Su codigo existente, aunque sea corto | Segun su ficha |

Por ejemplo, `6.1.90`, si esta libre y no reservado, puede ser un nuevo agrupador de tres segmentos, pero no una nueva cuenta con saldo. Para esta ultima se necesita un padre de tres segmentos y un cuarto numero. `6.1.14` esta reservado por su historial y no debe reutilizarse. Las cuentas historicas cortas no se renumeran para poder seleccionarlas.

## 4. Asignacion segura del numero

El formulario permite elegir tipo, grupo y cuenta principal. Muestra nombres y codigos y propone el siguiente numero de subcuenta. Cambiar un segmento superior limpia los inferiores para evitar conservar una rama anterior.

La sugerencia consulta los hijos actuales y las reservas historicas. Propone el siguiente despues del mayor numero ocupado o reservado. No rellena huecos automaticamente. Si llega a 99, ofrece por separado los huecos disponibles que no estan reservados; si no quedan, se elige otra cuenta principal.

Los codigos presentes en migraciones, codigos anteriores y auditoria quedan reservados cuando se liberan. Se rechaza reutilizarlos en otra alta. Los codigos historicos ya ocupados conservan su identidad actual.

Ejemplo: despues de eliminar una cuenta bancaria `.05` sin historial de saldos, su codigo queda reservado y la siguiente sugerencia es `.06`. El codigo del ISR retenido `2.1.04.04`, trasladado a `2.1.03.02`, tampoco se reutiliza para una cuota de la CSS.

Una sugerencia no reserva el numero antes de guardar. Si otra alta lo ocupa primero, el servidor rechaza el duplicado. El codigo no se modifica enviando un campo ignorado en la edicion: una recodificacion necesita su migracion de identidad.

## 5. Como se propone la clasificacion

### 5.1. Padre, antecesores y familia

Para `1.1.05.04`, el padre inmediato es `1.1.05`; los antecesores son `1`, `1.1` y `1.1.05`. La familia considerada incluye las cuentas activas con saldo posible situadas debajo del padre, no los agrupadores puros.

Todos los antecesores deben existir y estar activos. El padre debe admitir subcuentas. Si es una cuenta especifica intermedia, se requiere habilitarlas expresamente; conserva su saldo directo y pasa a general. Una hoja de cuatro segmentos no puede habilitar un quinto nivel.

### 5.2. Orden para el rubro

1. Se busca el rubro del padre o antecesor mas cercano confirmado y sin revision pendiente.
2. Si no existe, se busca un rubro unico en una familia confirmada y sin revision pendiente.
3. Si hay varios rubros sin uno heredado, se exige elegir. Tambien puede exigirse en un grupo personalizado sin informacion concluyente.
4. En los casos restantes se proponen reglas de seccion y raiz. Una propuesta basada solo en una regla general requiere revision cuando la raiz admite varios rubros.

| Seccion | Alternativa programada |
|---|---|
| 1.1 | Activos circulantes |
| 1.2 | Activos fijos |
| 1.3 | Otros activos |
| 2.1 | Pasivos circulantes |
| 2.2 | Pasivos a largo plazo |
| 6.3 y 6.7 | Gastos y perdidas no operativos |

Las alternativas por raiz son Otros activos, Pasivos circulantes, Capital contable, Ingresos operativos, Costo de ventas y Gastos de operacion, respectivamente. **No reemplazan una ambiguedad detectada ni una revision pendiente.**

La raiz 5 solo admite Costo de ventas; puede deducirse incluso en una rama nueva. En una nueva rama de activos se necesita mas informacion para escoger entre sus tres rubros.

### 5.3. Orden para el flujo

La propuesta puede venir de un padre confiable, de una familia con un unico tratamiento confirmado, de etiquetas coherentes o de una alternativa del rubro. Al guardar se validan nuevamente las elecciones.

| Situacion | Comportamiento actual |
|---|---|
| Padre confiable con flujo | Puede proponerlo |
| Familia homogenea confirmada | Puede usar su tratamiento compartido |
| Etiquetas que determinan un unico flujo | Puede deducirlo |
| Familia con varios flujos | Exige elegir o resolver el concepto con etiquetas coherentes |
| Padre pendiente de revision | No inventa el flujo de la hija por un predeterminado |
| Se elige otro rubro con varias opciones | Requiere resolver el flujo |
| Se envia un flujo explicito | Se utiliza solo si cumple las compatibilidades |

Las etiquetas se evalúan como conjunto. **La primera etiqueta seleccionada ya no gana por su orden.** Si identifican conceptos incompatibles, se bloquea la entrada.

Al cambiar rubro, el formulario limpia flujo y etiquetas para revisarlos. Al cambiar etiquetas, conserva un flujo compatible o selecciona la unica opcion disponible; si no existe ninguna, pide corregir la mezcla. Algunas decisiones se completan en el servidor al guardar, siempre con las mismas restricciones.

## 6. Los tratamientos de flujo

Operacion, Inversion y Financiamiento son las tres actividades. Las otras opciones son instrucciones para preparar o comprobar el metodo indirecto.

| Tratamiento | Utilizacion | Ejemplo |
|---|---|---|
| Operacion | Variaciones de activos o pasivos operativos | Inventario, clientes, proveedores |
| Inversion | Movimientos o inferencia por cambios de activos de inversion | Maquinaria, inversiones |
| Financiamiento | Movimientos o cambios de deuda y aportes | Prestamo, capital adicional |
| Conciliacion de efectivo | Efectivo inicial y final para comparar con el flujo | Banco con etiqueta caja |
| Ajuste no monetario | Ajuste a la utilidad por conceptos sin desembolso | Depreciacion, amortizacion |
| Sin flujo propio | No suma por si solo un cobro o pago | Depreciacion acumulada, reserva legal |
| Cierre sin flujo directo | Traslados o resultados acumulados en patrimonio | Utilidades acumuladas |
| Integra la utilidad neta | Ya participa en la utilidad inicial del metodo indirecto | Ventas, costos y gastos ordinarios |

| Rubro | Tratamientos tecnicamente permitidos |
|---|---|
| Activos circulantes | Operacion, Inversion, Conciliacion de efectivo, Sin flujo propio |
| Activos fijos | Inversion, Sin flujo propio |
| Otros activos | Operacion, Inversion, Sin flujo propio |
| Pasivos circulantes o a largo plazo | Operacion, Financiamiento, Sin flujo propio |
| Capital contable | Financiamiento, Cierre sin flujo directo, Sin flujo propio |
| Movimientos de cierre del patrimonio | Cierre sin flujo directo, Sin flujo propio |
| Ingresos operativos, devoluciones e ingresos no operativos | Integra la utilidad neta |
| Costos, gastos e ISR | Integra la utilidad neta, Ajuste no monetario |

Esta matriz no sustituye las etiquetas: un activo circulante puede admitir distintas opciones en general, pero una cuenta identificada como inventario requiere Operacion. Conciliacion de efectivo exige la etiqueta caja. Un gasto no puede tratarse como una variacion de capital de trabajo ni como una entrada de Financiamiento.

## 7. Naturaleza, contracuenta y signos

Activos, costos y gastos son normalmente deudores. Pasivos, patrimonio e ingresos son normalmente acreedores. Una contracuenta tiene naturaleza contraria a la normal de su raiz. Se validan juntos naturaleza y casilla de contracuenta.

Si la propuesta hereda una contracuenta, se exige revisar que el nuevo concepto tambien sea corrector. Las devoluciones y descuentos sobre ventas son contracuentas de ingresos; no basta elegir ese rubro manteniendo una naturaleza incompatible.

El importe presentado depende del rubro y de Debe/Haber:

| Rubros | Importe presentado |
|---|---|
| Activos, costos, gastos, ISR, devoluciones y cierre del patrimonio | Debe menos Haber |
| Pasivos, capital contable e ingresos | Haber menos Debe |

| Ejemplo | Debe | Haber | Presentacion |
|---|---:|---:|---|
| Maquinaria | 10,000 | 0 | +10,000 de activo |
| Depreciacion acumulada | 0 | 2,000 | -2,000 de activo |
| Gasto de electricidad | 100 | 0 | +100 de gasto; la formula de utilidad lo resta |
| Ventas | 0 | 1,000 | +1,000 de ingresos |
| Devoluciones sobre ventas | 100 | 0 | +100 de devoluciones; la formula lo resta a ventas |

Un gasto no es contracuenta solo porque reduce la utilidad. Un aumento de inventario se resta en el flujo por el metodo indirecto, no porque el inventario sea una contracuenta. No existe una casilla que signifique se resta en todos los reportes.

## 8. Etiquetas: significado y restricciones

Las etiquetas permiten reconocer partes de un rubro: caja, inventario y clientes pertenecen a activos circulantes, pero alimentan calculos distintos. Algunas etiquetas describen costos o gastos sin imponer un flujo propio; otras tienen restricciones especificas.

Se proponen las etiquetas de un padre confiable que recibe saldos o la interseccion de una familia confiable. La interseccion contiene solo las marcas presentes en todas las cuentas consideradas. Si una no tiene etiquetas, puede quedar vacia.

| Control | Ejemplo de rechazo |
|---|---|
| Etiqueta incompatible con rubro | inventario en proveedores |
| Etiqueta incompatible con flujo | depreciacion con Integra la utilidad neta |
| Conceptos excluyentes | caja e inventario en la misma cuenta |
| Etiqueta correctora sin contracuenta | depreciacion_acumulada con naturaleza normal de activo |
| Efectivo sin identificacion | Conciliacion de efectivo sin etiqueta caja |
| Etiqueta no reconocida | Una marca que no existe en el contrato del servidor |

`depreciacion_amortizacion` requiere Ajuste no monetario. `dividendos_declarados` usa Sin flujo propio o Cierre sin flujo directo: los dividendos pagados tienen un calculo especifico y no se convierten en una entrada de capital por heredar una etiqueta.

Las restricciones exactas de las 44 etiquetas aparecen en el anexo C. Cambiar un flujo explicitamente no permite saltarse esas restricciones.

## 9. Revision, confirmacion y estado activo

| Campo | Significado |
|---|---|
| Mapeo confirmado | La ficha tiene clasificacion completa y no conserva una revision automatica sin resolver |
| Requiere revision | Hay una condicion o una propuesta que debe comprobarse |
| Activa | Puede seleccionarse en el catalogo habitual |
| Inactiva | Conserva sus relaciones e historial, sin uso habitual en nuevas selecciones |

Una cuenta del catalogo puede tener mapeo confirmado y una condicion pendiente: los seeds conservan 10 casos asi. No significa que un hecho economico haya sido verificado por el programa. Las condiciones se muestran en el anexo D.

Una nueva hija no recibe certeza por pertenecer a un padre pendiente. Se explican los motivos, se conservan las notas disponibles y se exige resolver el flujo. En el formulario se pide revisar rubro, flujo, naturaleza y etiquetas. Una llamada directa sin revision expresa puede crear la cuenta pendiente, con mapeo sin confirmar, cuando los demas campos son validos.

La revision expresa no elude reglas incompatibles. Revisar un gasto no autoriza colocarlo en Financiamiento. La marca tampoco demuestra que se haya interpretado el nombre o que se hayan registrado todos los movimientos necesarios.

## 10. Grupo, general, especifica y alcance del saldo

| Tipo | Recibe saldo | Admite hijos | Uso |
|---|---|---|---|
| Grupo agrupador | No | Si | Organiza niveles |
| Cuenta general | Si | Si | Puede tener saldo propio y detalle |
| Cuenta especifica | Si | No | Registra su propio saldo |

El catalogo conserva cuentas historicas generales y especificas cortas. Una cuenta intermedia puede habilitar subcuentas expresamente y conservar sus importes. Las cuentas nuevas de cuatro segmentos son hojas: no se ofrece una casilla para crearles un quinto nivel.

El alcance aclara si el saldo de una general incluye a sus hijos:

| Alcance | Padre 1,000 e hija 200 | Interpretacion |
|---|---:|---|
| propio | 1,200 | Son importes adicionales |
| incluye_subcuentas | 1,000 | El detalle ya forma parte del padre |
| indeterminado | Requiere aclaracion | Se avisa de posible duplicacion |

La exclusión del detalle incluido se aplica tambien al flujo. Si el padre pasa de 1,000 a 1,200 y su hija de 200 a 400, con alcance incluye_subcuentas el aumento conjunto es **200**, no 400. Es el caso F20. Con alcance propio, ambos cambios son adicionales y suman 400, como en F21.

Los movimientos declarados son eventos; no se eliminan solo porque tengan igual importe o esten en padre e hija. Si describen el mismo evento, deben revisarse. El alcance del saldo no es una orden de borrar movimientos.

## 11. Como llegan las instrucciones a las formulas

### Estado de resultados

| Resultado | Relacion |
|---|---|
| Ventas netas | Ingresos operativos menos devoluciones |
| Utilidad bruta | Ventas netas menos costo de ventas |
| Utilidad operativa | Utilidad bruta menos gastos operativos |
| UAI | Utilidad operativa mas ingresos no operativos menos intereses y otros gastos no operativos |
| ISR | Tasa configurada por UAI positiva; con base no positiva, cero |
| Utilidad neta | UAI menos ISR calculado |

El caso usa 25 % de ISR como configuracion academica. La cuenta capturada de ISR se compara como referencia; los resultados utilizan el impuesto calculado. Esto no es una regla tributaria universal.

### Balance y cierre

Activos totales se comparan con Pasivos mas Patrimonio. Los importes correctores del activo ya tienen signo negativo de presentacion. En una balanza antes del cierre se calcula el cierre correspondiente; en estados cerrados no se repite. La utilidad repercute en patrimonio, sin convertir individualmente todas las cuentas de gastos en cuentas de Balance.

### Flujo indirecto

El flujo comienza con utilidad neta, agrega ajustes no monetarios y considera variaciones operativas y movimientos de Inversion y Financiamiento. Un activo operativo que aumenta se resta; un pasivo operativo que aumenta se suma. Si disminuyen, ocurre el efecto contrario.

Ejemplo: inventario de 1,000 a 1,500 aporta un ajuste operativo de -500. No demuestra por si solo cuanto se pago: tambien importan proveedores y operaciones sin efectivo.

Maquinaria de 5,000 a 7,000 tampoco prueba que se pagaron 2,000. Los movimientos declarados sustituyen inferencias de saldo en la familia correspondiente y distinguen compras, ventas, pagos y reconocimientos sin efectivo.

Dividendos pagados se calculan con decretados y variacion de dividendos por pagar, o con pagos declarados. La comprobacion final es:

**Efectivo inicial + Operacion + Inversion + Financiamiento = Efectivo final.**

F18 muestra por que se rechaza un gasto con Financiamiento. F19 muestra por que no se permite quitar caja a una cuenta de Conciliacion de efectivo. En las pruebas se fuerza su entrada cruda al motor unicamente para demostrar el efecto que evita el servidor.

## 12. Guardado, cambios simultaneos e historial

El servidor valida antes de escribir. Una conversion del padre y el alta se guardan juntas: si la entrada falla, se revierte la conversion. Los bloqueos de jerarquia coordinan altas y cambios de padres; la restriccion unica evita duplicados concurrentes.

La vista previa tiene un identificador de su contenido. El formulario lo envia al guardar. Si cambia la propuesta durante la edicion, se rechaza el alta y se carga otra propuesta para revisar. Las peticiones directas sin ese identificador se validan contra el estado actual, sin garantizar una vista previa anterior.

La auditoria conserva el codigo, el nombre, la clasificacion resuelta, su origen y si hubo revision expresa. Los campos desconocidos de creacion y edicion se rechazan para evitar que una peticion parezca cambiar algo que el servidor ignoro.

## 13. Catalogo corregido y persistencia

El catalogo corregido v2.0 ya esta traducido a `catalog_original.json` y `catalog_altamira.json`. Conserva 192 cuentas y 50 identidades del caso Altamira. Cambian campos de 36 entradas, incluida la ubicacion de ISR retenido, etiquetas, nombres, un rubro y 10 marcas de revision.

| Correccion | Resultado |
|---|---|
| ISR retenido por pagar | `2.1.03.02`, dentro de retenciones y tributos |
| Intereses por arrendamientos financieros | Nombre corregido en `6.3.03`, etiqueta intereses y condicion de revision |
| Multas y recargos fiscales | `6.4.01`, rubro no operativo |
| Otras perdidas no operativas | Nombre actualizado de `6.7` y `6.7.01` |
| Costos y servicios | Etiquetas completadas para identificar sus conceptos |

La ronda 006 prepara el cambio de codigo conservando identidad e importes. La realineacion 007 actualiza las fichas del seed una vez al ejecutar el inicializador en una base existente. Despues, reiniciar no vuelve a aplicar esa realineacion. La generacion repetida de seeds produce los mismos archivos y conserva importes.

Los archivos de referencia no son una consulta a la base activa. Una instalacion existente recibe la actualizacion cuando se ejecuta su inicializador. La validacion de estas modificaciones se realizo con SQLite temporal y motor; PostgreSQL y navegador requieren su ejecucion aparte.

## 14. Preguntas frecuentes y recorrido recomendado

**¿Es malo que un caso se bloquee?** Si el caso contiene un codigo invalido, una reserva historica o una clasificacion incompatible, el bloqueo es el resultado correcto. Una prueba negativa pasa cuando se rechaza la entrada prevista.

**¿Cada numero tiene su flujo?** El codigo identifica una ubicacion. El catalogo y las reglas proponen el tratamiento; las excepciones necesitan datos y revision.

**¿Puedo crear una cuenta que reciba saldo con tres segmentos?** Las nuevas requieren cuatro. Los tres segmentos nuevos se usan para agrupadores; las cuentas historicas cortas existentes siguen disponibles.

**¿Cambiar el nombre reclasifica la cuenta?** No. El nombre se usa para identificar, mostrar y buscar. Elegir un gasto debajo de inventarios puede seguir siendo un error del usuario aunque la ficha tecnica sea completa.

**¿Una opcion explicita siempre gana?** Solo dentro de las compatibilidades. No permite mezclar inventario con deuda ni enviar un flujo incompatible con la etiqueta elegida.

**¿Mapeo confirmado equivale a revision contable completa?** No. La ficha necesita datos suficientes y coherentes; la pertinencia economica y los movimientos reales requieren criterio del usuario.

El recorrido es: elegir una ubicacion adecuada, revisar la propuesta, resolver rubro o flujo ambiguos, habilitar al padre cuando corresponda, revisar excepciones, guardar y capturar importes. Una cuenta no se vuelve correcta por tener todos sus campos llenos.
