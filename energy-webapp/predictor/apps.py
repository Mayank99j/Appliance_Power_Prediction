"""App configuration for predictor."""
from django.apps import AppConfig
import logging

logger = logging.getLogger('predictor')

class PredictorConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'predictor'

    def ready(self):
        """Load the ML model once at startup if assets exist."""
        try:
            from predictor.services.predictor import get_model_bundle
            bundle = get_model_bundle()
            if bundle:
                logger.info("Predictor model loaded successfully at startup.")
        except Exception as exc:
            logger.info("Model not loaded at startup (may be before export_assets): %s", exc)
