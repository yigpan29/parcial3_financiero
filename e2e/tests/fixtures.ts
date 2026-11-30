import { APIRequestContext, Locator, Page, expect, test as base } from '@playwright/test';

export interface Sandbox {
  id: number;
  name: string;
  periods: Record<number, number>;
}

/**
 * Escenario duplicado y aislado para las pruebas que escriben datos.
 * Se crea por la API antes de la prueba y se elimina al terminar, de modo que
 * el caso base de Altamira nunca queda modificado (RF-10).
 */
export const test = base.extend<{ sandbox: Sandbox }>({
  sandbox: async ({ request }, use) => {
    const scenarios = await (await request.get('/api/scenarios')).json();
    const baseScenario = scenarios.scenarios.find((item: { is_base: boolean }) => item.is_base);
    const name = `e2e ${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 6)}`;

    const response = await request.post(`/api/scenarios/${baseScenario.id}/clone`, {
      data: { name },
    });
    expect(response.status(), 'no se pudo duplicar el escenario base').toBe(201);
    const scenario = (await response.json()).scenario;

    const periods: Record<number, number> = {};
    for (const period of scenario.periods) periods[period.year] = period.id;

    await use({ id: scenario.id, name, periods });

    await request.delete(`/api/scenarios/${scenario.id}`);
  },
});

export { expect };

// --------------------------------------------------------------------------
// Utilidades compartidas
// --------------------------------------------------------------------------

/** Abre un módulo por su ruta y espera a que termine la carga inicial. */
export async function openModule(page: Page, route: string): Promise<void> {
  await page.goto(`/#/${route}`);
  await expect(page.locator('h1')).toBeVisible();
  await expect(page.locator('main')).toHaveAttribute('aria-busy', 'false');
}

/** Selecciona un escenario por su nombre en la barra superior. */
export async function useScenario(page: Page, name: string): Promise<void> {
  await expect(page.locator('#escenario')).toBeVisible();
  const [selected] = await page.selectOption('#escenario', { label: name });
  await expect(page.locator('#escenario')).toHaveValue(selected);
  await expect(page.locator('main')).toHaveAttribute('aria-busy', 'false');
}

/** Selecciona el período objetivo. */
export async function useYear(page: Page, year: number): Promise<void> {
  await page.selectOption('#periodo', String(year));
}

/** Celda editable de la balanza: "Debe" o "Haber" de una cuenta. */
export function cell(page: Page, field: 'Debe' | 'Haber', account: string): Locator {
  return page.getByLabel(`${field} de ${account}`, { exact: true });
}

/** Valor mostrado en un indicador de la cabecera. */
export function kpi(page: Page, testId: string): Locator {
  return page.getByTestId(testId).getByTestId('kpi-value');
}

/** Escribe un importe en una celda y confirma con Enter (autoguardado). */
export async function typeInCell(target: Locator, value: string): Promise<void> {
  await target.click();
  await target.press('ControlOrMeta+a');
  await target.pressSequentially(value, { delay: 15 });
  await target.press('Enter');
}

/**
 * Navega por el menú lateral sin recargar la página, para conservar el
 * escenario y el período seleccionados.
 */
export async function goModule(page: Page, enlace: string): Promise<void> {
  await page.getByRole('link', { name: enlace, exact: true }).click();
  await expect(page.locator('h1')).toBeVisible();
}

/** Espera a que el indicador de guardado confirme la operación. */
export async function expectSaved(page: Page): Promise<void> {
  await expect(page.getByTestId('save-state')).toContainText(/Guardado|Sin cambios pendientes/);
}

/**
 * Pega un bloque tabulado como lo haría Excel. Se emite el evento de pegado
 * real sobre la celda, de modo que se ejercita la misma ruta que usa el usuario.
 */
export async function pasteRange(target: Locator, text: string): Promise<void> {
  await target.click();
  await target.evaluate((element, value) => {
    const data = new DataTransfer();
    data.setData('text/plain', value as string);
    element.dispatchEvent(new ClipboardEvent('paste', {
      clipboardData: data, bubbles: true, cancelable: true,
    }));
  }, text);
}

/** Estado de una conciliación del panel de validación. */
export function check(page: Page, key: string): Locator {
  return page.getByTestId(`check-${key}`);
}

/** Borra una cuenta creada durante una prueba, junto con su fila del período. */
export async function removeAccount(
  request: APIRequestContext, periodId: number, code: string,
): Promise<void> {
  await request.delete(`/api/periods/${periodId}/balances/${encodeURIComponent(code)}`);
  const found = await (await request.get(
    `/api/accounts?query=${encodeURIComponent(code)}&include_inactive=true`)).json();
  const account = found.accounts.find((item: { code: string }) => item.code === code);
  if (account) await request.delete(`/api/accounts/${account.id}`);
}
