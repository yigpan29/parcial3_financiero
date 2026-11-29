# Corrección de la ronda de migración 002

La ronda `002_recodificacion_altamira` reutiliza códigos con significados distintos. En el catálogo anterior, `1.1.12` identifica el grupo **Inventarios industriales** y `1.1.13` identifica **Valores negociables**. El plan trasladaba los tres inventarios a `1.1.11.01`–`1.1.11.03` y Valores negociables a `1.1.12`, pero no liberaba antes el código del grupo antiguo. Una base con esa estructura podía detener la migración por destino ocupado.

## Dos bloqueos de la misma ronda

La operación estructural `rename_group` traslada el grupo de inventarios de `1.1.12` a `1.1.11` dentro de la misma ronda. Participa en la fase temporal que libera los códigos anteriores antes de reasignarlos. Después, Valores negociables puede ocupar `1.1.12` y los inventarios quedan bajo su grupo correcto.

La misma ronda tenía otro cruce de identidades en `2.1.09`. Ese código podía pertenecer a **Dividendos por pagar**, cuenta 15 del caso que se traslada a `2.1.02.03`, mientras otra operación intentaba retirar un antiguo grupo llamado **Documentos por pagar** en `2.1.09`. Aunque esa retirada se omitía por no coincidir la identidad, la fase final recuperaba del registro temporal la cuenta de Dividendos preparada por su renombrado. Podía intentar retirarla y bloquear la actualización al encontrar su historial; sin historial, existía riesgo de eliminar una identidad equivocada.

La corrección separa los grupos cuya retirada fue validada (`staged_drop_groups`) de las cuentas preparadas para renombrar. La fase final sólo consulta el primer registro. Dividendos conserva su identidad e historial y el mecanismo sigue permitiendo retirar los grupos auténticos que queden vacíos. Ambos ajustes son necesarios para completar la actualización del catálogo anterior: liberar el grupo de inventarios resuelve la colisión inicial y separar las retiradas evita el bloqueo posterior de Dividendos.

El traslado sólo se admite si el origen es un grupo de `extension_altamira`, tiene el nombre esperado y no representa una cuenta numerada del caso (`case_number` vacío). No basta con coincidir en el código. Las cuentas personalizadas y las identidades diferentes quedan protegidas; un destino ocupado provoca un error y la transacción se revierte, sin sobrescribir otra cuenta. Antes de modificar datos se comprueba también la jerarquía futura de los descendientes. Si una cuenta personalizada quedaría con el prefijo anterior bajo el grupo nuevo, la migración se detiene antes de retirar restricciones o cambiar datos, e identifica en el error el código que requiere revisión; no la renumera automáticamente. Una cuenta personalizada que ya tenga código y padre coherentes con el destino se conserva.

## Datos conservados y aplicación

Esta operación adicional cambia el código de la misma fila del grupo, conservando su identificador y sus relaciones. No elimina saldos, movimientos, etiquetas ni historial, ni altera sus importes. La jerarquía del catálogo se recompone con el mecanismo existente y la recodificación queda registrada en auditoría.

Se mantiene el identificador de la ronda. Una base vacía carga directamente el catálogo vigente y una base con la ronda 002 ya aplicada no la repite. **No se deben borrar sus registros de aplicación ni forzar rondas anteriores para instalar esta corrección.** El ajuste atiende bases que todavía tienen pendiente esa ronda; cualquier reparación de una base ya migrada necesita un diagnóstico propio.

## Validación enfocada

La comprobación debe cubrir el catálogo anterior completo con su grupo de inventarios, las tres cuentas de inventario, Valores negociables y Dividendos por pagar, incluida la retirada de grupos obsoletos auténticos: migración completa, identidades y relaciones correctas, importes intactos y auditoría del grupo. También debe comprobar bases vacías y ya migradas, segunda ejecución sin cambios, y rechazo seguro de identidades distintas o destinos ocupados.

Las 27 operaciones de cuentas numeradas del caso mantienen sus correspondencias anteriores; `rename_group` es una operación estructural adicional. Las pruebas del plan deben distinguir ambas sin debilitar sus controles de identidad. Los resultados concretos de las ejecuciones se registran en la entrega del cambio.

## Resultado de la actualización histórica

Se reprodujo una base completa con el inicializador original de `ab67701ceab6b6aac04e9eabba4920f47132edda`: 194 cuentas y 128 saldos históricos. Antes de actualizar se añadieron dos cuentas personalizadas, un saldo personalizado y dos movimientos. Con ambas correcciones, el inicializador actual terminó correctamente y una segunda ejecución también terminó sin cambios.

Se conservaron las 50 identidades del caso con su código final esperado, los identificadores e importes de los 128 saldos originales y del saldo personalizado, los dos movimientos, las cuentas personalizadas y la auditoría previa. El grupo de inventarios conservó el identificador 157 en `1.1.11`, sus hijos conservaron los identificadores 158, 159 y 160 y el padre 157; Valores negociables conservó el identificador 161 en `1.1.12`.

Las instantáneas posteriores a la actualización y a su repetición fueron idénticas: SHA-256 `0d4777ea4ebf8355a76fdae02f22b1ce7035fdf5ad403f4958be2931a8d932aa`. La evidencia de ejecución quedó en `outputs/fix-migracion/upgrade-final.log` y `outputs/fix-migracion/summary.json` del área de trabajo de validación.

La validación enfocada final terminó con **15 pruebas aprobadas, ninguna fallida ni omitida, en 20,54 segundos**: 12 casos parametrizados nuevos de `test_migracion_legacy.py` y tres casos existentes seleccionados. Incluye la regresión de retirada de grupos por identidad. Evidencia: `outputs/fix-migracion/focused-final.log`.
