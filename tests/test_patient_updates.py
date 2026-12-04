import asyncio
import unittest

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.main import update_patient_acuity
from app.models import Patient, PatientAudit


class TestPatientUpdates(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.db = sessionmaker(bind=self.engine)()
        self.patient = Patient(
            name="Alice Smith", age=25, department="ER", acuity_level=3
        )
        self.db.add(self.patient)
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_invalid_acuity_does_not_change_patient_or_add_audit(self):
        for acuity in (0, 6):
            with self.subTest(acuity=acuity):
                with self.assertRaises(HTTPException) as error:
                    asyncio.run(update_patient_acuity(
                        patient_id=self.patient.id, new_acuity=acuity, db=self.db
                    ))
                self.assertEqual(error.exception.status_code, 422)
                self.db.refresh(self.patient)
                self.assertEqual(self.patient.acuity_level, 3)
                self.assertEqual(self.db.query(PatientAudit).count(), 0)


if __name__ == "__main__":
    unittest.main()
