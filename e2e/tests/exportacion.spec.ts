import { statSync } from 'node:fs';
import { expect, openModule, test } from './fixtures';

/**
 * T31 — RF-13: cada módulo exporta a XLSX y PDF desde su propia pantalla.
 * Se descarga el archivo real y se comprueba su nombre, su firma binaria y que
 * no venga vacío.
 */

const MODULOS: { modulo: string; ruta: string }[] = [
  { modulo: 'completo', ruta: 'inicio' },
  { modulo: 'captura', ruta: 'captura' },
  { modulo: 'resultados', ruta: 'resultados' },
  { modulo: 'balance', ruta: 'balance' },
  { modulo: 'flujo', ruta: 'flujo' },
  { modulo: 'razones', ruta: 'razones' },
  { modulo: 'analisis', ruta: 'analisis' },
  { modulo: 'indicadores', ruta: 'indicadores' },
  { modulo: 'validacion', ruta: 'herramientas' },
];

const FIRMAS: Record<string, Buffer> = {
  xlsx: Buffer.from('PK'),
  pdf: Buffer.from('%PDF-'),
};

for (const { modulo, ruta } of MODULOS) {
  test(`T31 · ${modulo} se exporta a XLSX y PDF`, async ({ page }) => {
    await openModule(page, ruta);

    for (const formato of ['XLSX', 'PDF'] as const) {
      const extension = formato.toLowerCase();
      const [descarga] = await Promise.all([
        page.waitForEvent('download', { timeout: 30_000 }),
        page.getByRole('link', { name: `Exportar ${formato}` }).first().click(),
      ]);

      expect(descarga.suggestedFilename()).toBe(`altamira_${modulo}_2025.${extension}`);
      const ruta_archivo = await descarga.path();
      expect(ruta_archivo, 'la descarga no produjo archivo').toBeTruthy();
      const tamano = statSync(ruta_archivo!).size;
      expect(tamano, `el ${extension} de ${modulo} llegó vacío`).toBeGreaterThan(1200);

      const cabecera = Buffer.alloc(FIRMAS[extension].length);
      const { openSync, readSync, closeSync } = await import('node:fs');
      const descriptor = openSync(ruta_archivo!, 'r');
      readSync(descriptor, cabecera, 0, cabecera.length, 0);
      closeSync(descriptor);
      expect(cabecera.equals(FIRMAS[extension]),
        `el archivo ${extension} no tiene la firma esperada`).toBe(true);

      await descarga.delete();
    }
  });
}

test('los reportes de un período descuadrado salen marcados como provisionales',
  async ({ page, request, sandbox }) => {
    await request.put(`/api/periods/${sandbox.periods[2025]}/balances`, {
      data: { rows: [{ code: '1.2.01', debit: '700000', credit: '0' }] },
    });

    await openModule(page, 'balance');
    await page.selectOption('#escenario', { label: sandbox.name });
    await expect(page.getByText('Resultados provisionales', { exact: true })).toBeVisible();

    const [descarga] = await Promise.all([
      page.waitForEvent('download', { timeout: 30_000 }),
      page.getByRole('link', { name: 'Exportar PDF' }).first().click(),
    ]);
    const ruta = await descarga.path();
    expect(statSync(ruta!).size).toBeGreaterThan(1200);
    await descarga.delete();
  });
