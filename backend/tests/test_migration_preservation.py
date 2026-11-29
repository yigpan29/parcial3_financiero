"""Una realineacion nunca usa nombres como orden de borrado de datos del usuario."""

from decimal import Decimal
import unittest
from unittest.mock import patch

from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session

from app import models
from app.recode import realign_catalog
from app.seedload import seed_payload
from app.seedstore import seed_database


class MigrationPreservationTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        models.Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)
        self.session.execute(text("CREATE TABLE schema_migrations (version TEXT PRIMARY KEY)"))
        seed_database(self.session)
        self.session.commit()
        self.name = "Otros activos corrientes del usuario"

    def tearDown(self):
        self.session.close()
        self.engine.dispose()

    def add_custom_accounts(self, with_child=False):
        session = self.session
        parent = session.scalar(select(models.Account).where(models.Account.code == "1.1"))
        accounts = [
            models.Account(code=f"1.1.{number}", name=self.name, parent_id=parent.id,
                           nature="deudora", origin="personalizada", alias=f"Alias {number}",
                           active=number == 98, allows_children=with_child and number == 98,
                           balance_scope="propio" if with_child and number == 98 else None,
                           report_bucket="activo_corriente", cashflow_bucket="operacion",
                           mapping_confirmed=True, needs_review=False, note="Nota del usuario")
            for number in (98, 99)
        ]
        session.add_all(accounts)
        session.flush()
        if with_child:
            child = models.Account(code="1.1.98.01", name="Detalle conservado",
                                   parent_id=accounts[0].id, nature="deudora", origin="personalizada")
            session.add(child)
            session.flush()
            accounts.append(child)
        periods = list(session.scalars(select(models.Period).order_by(models.Period.year)))
        for index, account in enumerate(accounts, 1):
            session.add(models.AccountTag(account_id=account.id, tag="inventario"))
            for period in periods:
                session.add(models.Balance(period_id=period.id, account_id=account.id,
                                           debit=Decimal(index * period.year), credit=Decimal("0")))
                session.add(models.CashflowMovement(
                    period_id=period.id, account_id=account.id, section="operacion",
                    movement_type="pago", amount=Decimal("-12.34"), non_cash=False,
                    note=f"Movimiento propio {period.year}"))
            models.record_audit(session, "accounts", account.id, "crear",
                                new_value=account.code, context="historial del usuario")
        session.commit()
        return [account.id for account in accounts]

    def snapshot(self, account_ids):
        session = self.session
        session.expire_all()
        result = {}
        for model in (models.Account, models.Balance, models.CashflowMovement, models.AccountTag):
            column = model.id if model is models.Account else model.account_id
            rows = list(session.scalars(select(model).where(column.in_(account_ids))))
            result[model.__tablename__] = sorted(
                [tuple(getattr(row, c.name) for c in model.__table__.columns) for row in rows],
                key=repr,
            )
        audits = session.scalars(select(models.AuditLog).where(
            models.AuditLog.entity == "accounts",
            models.AuditLog.entity_id.in_([str(i) for i in account_ids])))
        result["audit_log"] = sorted(
            [tuple(getattr(row, c.name) for c in models.AuditLog.__table__.columns) for row in audits],
            key=repr,
        )
        return result

    def test_seed_antiguo_con_exclusiones_no_borra_cuentas_ni_historial(self):
        ids = self.add_custom_accounts()
        before = self.snapshot(ids)
        legacy = seed_payload()
        legacy["catalog_altamira"]["excluded_custom_accounts"] = [self.name]
        with patch("app.recode.seed_payload", return_value=legacy):
            report = realign_catalog(self.session)
            self.assertEqual(report["accion"], "aplicada")
            expected_total = (len(legacy["catalog_original"]["accounts"])
                              + len(legacy["catalog_altamira"]["accounts"]) + len(ids))
            self.assertEqual(report["total"], expected_total)
            self.session.commit()
        self.assertEqual(self.snapshot(ids), before)

    def test_homonimos_con_subcuentas_no_bloquean_la_migracion(self):
        ids = self.add_custom_accounts(with_child=True)
        before = self.snapshot(ids)
        self.assertEqual(realign_catalog(self.session)["accion"], "aplicada")
        self.session.commit()
        self.assertEqual(self.snapshot(ids), before)

    def test_reiniciar_y_forzar_realineacion_conserva_los_datos(self):
        ids = self.add_custom_accounts(with_child=True)
        before = self.snapshot(ids)
        self.assertEqual(realign_catalog(self.session)["accion"], "aplicada")
        self.session.commit()
        self.assertEqual(realign_catalog(self.session)["accion"], "sin_cambios")
        self.session.commit()
        self.assertEqual(realign_catalog(self.session, force=True)["accion"], "aplicada")
        self.session.commit()
        self.assertEqual(self.snapshot(ids), before)


if __name__ == "__main__":
    unittest.main()
