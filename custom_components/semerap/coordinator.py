"""Data update coordinator and persistent archive for SEMERAP."""
from __future__ import annotations

import logging
import math
from datetime import date, timedelta
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import SemerapAuthError, SemerapClient, SemerapError
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)
STORAGE_VERSION = 1


def _is_valid_number(value: Any) -> bool:
    """Return whether a value is a finite, nonnegative number."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return False
    try:
        return math.isfinite(value) and value >= 0
    except (OverflowError, TypeError):
        return False


def _normalize_reading(item: Any) -> dict[str, Any] | None:
    """Validate and normalize a reading received from SEMERAP or an import."""
    if not isinstance(item, dict):
        return None

    try:
        reading_date = date.fromisoformat(str(item["date"]))
        index = item["index"]
        if not _is_valid_number(index):
            return None
    except (KeyError, TypeError, ValueError, OverflowError):
        return None

    record = {"date": reading_date.isoformat(), "index": index}
    for key in ("consumption", "dailyCons", "avgCons"):
        value = item.get(key)
        if _is_valid_number(value):
            record[key] = value

    for key in ("type", "counterRef"):
        value = item.get(key)
        if isinstance(value, str):
            record[key] = value

    return record


class SemerapCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Retrieve SEMERAP readings and maintain a per-meter local archive."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: SemerapClient,
        pdc: str,
        notify_new_readings: bool = True,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"SEMERAP {pdc}",
            update_interval=timedelta(days=1),
        )
        self.client = client
        self.pdc = pdc
        self.notify_new_readings = notify_new_readings
        self._store = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{pdc}.readings")
        self._archive: dict[str, dict[str, Any]] = {}

    async def async_load_archive(self) -> None:
        """Load previously stored readings for this metering point."""
        stored = await self._store.async_load()
        rows = stored.get("readings", []) if isinstance(stored, dict) else []
        for row in rows if isinstance(rows, list) else []:
            record = _normalize_reading(row)
            if record:
                self._archive[record["date"]] = record

    async def async_import_readings(self, rows: list[dict[str, Any]]) -> int:
        """Validate and persist historical readings without overwriting API data."""
        incoming: dict[str, dict[str, Any]] = {}
        for position, row in enumerate(rows, start=1):
            normalized = _normalize_reading(row)
            if normalized is None:
                raise HomeAssistantError(
                    f"Invalid reading #{position}: expected ISO date YYYY-MM-DD, "
                    "nonnegative numeric index and optional numeric consumption"
                )
            if row.get("consumption") is not None and "consumption" not in normalized:
                raise HomeAssistantError(f"Invalid consumption in reading #{position}")
            if normalized["date"] in incoming:
                raise HomeAssistantError(
                    f"Duplicate date within import: {normalized['date']}"
                )
            incoming[normalized["date"]] = normalized

        added = {
            reading_date: row
            for reading_date, row in incoming.items()
            if reading_date not in self._archive
        }
        if not added:
            return 0

        updated = {**self._archive, **added}
        try:
            await self._store.async_save(
                {
                    "pdc_ref": self.pdc,
                    "readings": sorted(
                        updated.values(), key=lambda reading: reading["date"]
                    ),
                }
            )
        except Exception as err:
            raise HomeAssistantError(
                "Could not save SEMERAP historical readings"
            ) from err

        self._archive = updated
        self.async_set_updated_data(self._result())
        return len(added)

    def _result(self) -> dict[str, Any]:
        """Build the coordinator payload from the local archive."""
        history = sorted(
            self._archive.values(),
            key=lambda reading: reading["date"],
            reverse=True,
        )
        return {"latest": history[0], "history": history}

    def _notify_new_reading(self, reading: dict[str, Any]) -> None:
        """Create one persistent Home Assistant notification for a new reading."""
        reading_date = date.fromisoformat(reading["date"])
        message = (
            f"Un nouveau relevé de consommation d'eau a été reçu pour le compteur "
            f"SEMERAP **{self.pdc}**.\n\n"
            f"- **Date du relevé :** {reading_date.strftime('%d/%m/%Y')}\n"
            f"- **Index compteur :** {reading['index']:g} m³"
        )
        consumption = reading.get("consumption")
        if consumption is not None:
            message += (
                f"\n- **Consommation depuis le précédent relevé :** "
                f"{consumption:g} m³"
            )

        notification_id = f"semerap_{self.pdc}_{reading['date']}"
        persistent_notification.async_create(
            self.hass,
            message,
            title="Nouveau relevé SEMERAP",
            notification_id=notification_id,
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch new statements, persist them and notify on genuinely new readings."""
        try:
            rows = await self.client.statements(self.pdc)
        except SemerapAuthError as err:
            raise ConfigEntryAuthFailed("SEMERAP authentication failed") from err
        except SemerapError as err:
            raise UpdateFailed(str(err)) from err

        if not isinstance(rows, list):
            raise UpdateFailed("Invalid SEMERAP readings")

        previous_latest_date = max(self._archive, default=None)
        incoming: dict[str, dict[str, Any]] = {}
        for row in rows:
            normalized = _normalize_reading(row)
            if normalized:
                incoming[normalized["date"]] = normalized

        new_readings = sorted(
            (
                reading
                for reading_date, reading in incoming.items()
                if previous_latest_date is not None
                and reading_date > previous_latest_date
            ),
            key=lambda reading: reading["date"],
        )

        if incoming:
            updated = dict(self._archive)
            updated.update(incoming)
            if updated != self._archive:
                try:
                    await self._store.async_save(
                        {
                            "pdc_ref": self.pdc,
                            "readings": sorted(
                                updated.values(),
                                key=lambda reading: reading["date"],
                            ),
                        }
                    )
                except Exception as err:
                    raise UpdateFailed("Could not persist SEMERAP readings") from err

                self._archive = updated

                if self.notify_new_readings:
                    for reading in new_readings:
                        try:
                            self._notify_new_reading(reading)
                        except Exception:
                            _LOGGER.exception(
                                "Could not create notification for SEMERAP reading "
                                "%s (%s)",
                                reading["date"],
                                self.pdc,
                            )

        if not self._archive:
            raise UpdateFailed("No valid SEMERAP readings")

        return self._result()
