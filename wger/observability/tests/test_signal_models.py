"""
The PMOVES signal handlers against the real upstream models.

The mock-based suite in pmoves/tests/test_wger_signals.py cannot notice a model
that was removed or a field that was renamed: a MagicMock answers any attribute.
Upstream removed wger.weight.models.WeightEntry and replaced WorkoutSession's
date/time_start/time_end with datetime_start/datetime_end, and the handlers kept
reading the old names. These tests save real rows so the handlers run against
the schema the server actually has.
"""

# Standard Library
import datetime
from decimal import Decimal
from unittest import mock

# Django
from django.contrib.auth.models import User
from django.utils import timezone

# wger
from wger.core.tests.base_testcase import WgerTestCase
from wger.manager.models import WorkoutSession
from wger.measurements.models import (
    Category,
    Measurement,
)


class SignalHandlersAgainstModelsTest(WgerTestCase):
    def setUp(self):
        super().setUp()
        # A fixture user, so the profile's language foreign keys resolve
        self.user = User.objects.get(username='test')

    def test_signals_module_imports(self):
        # ObservabilityConfig.ready() imports this unconditionally; a dangling
        # import here stops Django from starting at all.
        import wger.observability.signals  # noqa: F401

    def test_closed_session_publishes_duration_from_datetimes(self):
        start = timezone.now() - datetime.timedelta(hours=1)
        end = start + datetime.timedelta(minutes=45)
        with mock.patch(
            'wger.observability.signals.sync_publish_workout_completed', return_value=True
        ) as publish:
            WorkoutSession.objects.create(user=self.user, datetime_start=start, datetime_end=end)

        publish.assert_called_once()
        kwargs = publish.call_args.kwargs
        self.assertEqual(kwargs['user_id'], self.user.id)
        self.assertEqual(kwargs['duration_seconds'], 45 * 60)
        self.assertEqual(kwargs['date'], start.isoformat())
        self.assertFalse(kwargs['metadata']['in_progress'])

    def test_open_session_publishes_zero_duration(self):
        with mock.patch(
            'wger.observability.signals.sync_publish_workout_completed', return_value=True
        ) as publish:
            WorkoutSession.objects.create(user=self.user)

        kwargs = publish.call_args.kwargs
        self.assertEqual(kwargs['duration_seconds'], 0)
        self.assertTrue(kwargs['metadata']['in_progress'])

    def test_body_weight_measurement_publishes_weight_in_kg(self):
        # The user's body weight category already exists (kg); the entry
        # carries its own unit, which is the case the handler must convert
        category = Category.get_or_create_body_weight(self.user, unit='kg')
        with mock.patch(
            'wger.observability.signals.sync_publish_metric_update', return_value=True
        ) as publish:
            Measurement.objects.create(
                category=category,
                date=timezone.now(),
                value=Decimal('176.37'),
                extra_data={'unit': 'lb'},
            )

        weight_calls = [c for c in publish.call_args_list if c.kwargs['metric_type'] == 'weight']
        self.assertEqual(len(weight_calls), 1)
        kwargs = weight_calls[0].kwargs
        self.assertEqual(kwargs['user_id'], self.user.id)
        self.assertEqual(kwargs['unit'], 'kg')
        self.assertAlmostEqual(kwargs['value'], 80.0, places=1)
