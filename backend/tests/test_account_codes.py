import unittest

from app.engine.account_codes import canonical_code, next_child_codes, validate_code, validate_new_account_code
from app.seedload import seed_accounts


class AccountCodeTests(unittest.TestCase):
    def test_todo_el_catalogo_historico_se_conserva(self):
        for account in seed_accounts():
            with self.subTest(code=account.code):
                self.assertEqual(validate_code(account.code), [])
                self.assertEqual(canonical_code(account.code), account.code)

    def test_altas_exigen_cuatro_segmentos_y_valores_positivos(self):
        for code in ('6.11', '6.1.14', '1.1.01.01.01', '1.0.01.01', '1.1.00.01', '1.1.01.00', '7.1.01.01', '1.1.01.100', '1.١.01.01'):
            with self.subTest(code=code):
                self.assertTrue(validate_new_account_code(canonical_code(code)))
        for code in ('1.1.01.01', '6.99.99.99', '1.1.1.4'):
            with self.subTest(code=code):
                self.assertEqual(validate_new_account_code(canonical_code(code)), [])

    def test_normaliza_ceros_y_conserva_identidad(self):
        self.assertEqual(canonical_code(' 1.01.1.2. '), '1.1.01.02')
        self.assertEqual(canonical_code('3.2'), '3.2')

    def test_siguiente_codigo_no_reutiliza_huecos(self):
        self.assertEqual(next_child_codes('1.1.01', ['1.1.01.01', '1.1.01.03']),
                         ('1.1.01.04', ['1.1.01.02']))

    def test_no_propone_cien_ni_un_quinto_nivel(self):
        proposed, free = next_child_codes('1.1.01', ['1.1.01.99'])
        self.assertIsNone(proposed)
        self.assertEqual(len(free), 98)
        self.assertEqual(next_child_codes('1.1.01.01', []), (None, []))

    def test_segmento_99_y_grupo_vacio(self):
        self.assertEqual(next_child_codes('1.1.01', ['1.1.01.98'])[0], '1.1.01.99')
        self.assertEqual(next_child_codes('1.1.01', []), ('1.1.01.01', []))


if __name__ == '__main__':
    unittest.main()
