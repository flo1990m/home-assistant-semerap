"""Water meter index, historical statistics and archived statement data."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import CONF_PDC, DOMAIN
from .coordinator import SemerapCoordinator


@dataclass(frozen=True, kw_only=True)
class SemerapSensorDescription(SensorEntityDescription):
    """Describe a SEMERAP sensor."""

    field: str


SENSORS = (
    SemerapSensorDescription(
        key="index",
        name="Index compteur",
        field="index",
        native_unit_of_measurement="m³",
        device_class=SensorDeviceClass.WATER,
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    SemerapSensorDescription(
        key="consumption",
        name="Consommation dernier relevé",
        field="consumption",
        native_unit_of_measurement="m³",
    ),
    SemerapSensorDescription(
        key="daily",
        name="Moyenne quotidienne dernière période",
        field="dailyCons",
        native_unit_of_measurement="m³/d",
    ),
    SemerapSensorDescription(
        key="date",
        name="Date dernier relevé",
        field="date",
        device_class=SensorDeviceClass.DATE,
    ),
    SemerapSensorDescription(
        key="avg",
        name="Moyenne historique du fournisseur",
        field="avgCons",
        native_unit_of_measurement="m³",
    ),
    SemerapSensorDescription(
        key="date_fr",
        name="Date dernier relevé (français)",
        field="date_fr",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up SEMERAP sensors."""
    coordinator: SemerapCoordinator = entry.runtime_data
    async_add_entities(
        SemerapSensor(coordinator, entry, description)
        for description in SENSORS
    )


class SemerapSensor(CoordinatorEntity[SemerapCoordinator], SensorEntity):
    """Represent one SEMERAP data point."""

    entity_description: SemerapSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: SemerapCoordinator,
        entry: ConfigEntry,
        description: SemerapSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        pdc = str(entry.data[CONF_PDC])
        self._attr_unique_id = f"{pdc}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, pdc)},
            name=f"Compteur eau SEMERAP {pdc}",
            manufacturer="SEMERAP",
        )

    @property
    def native_value(self):
        row = self.coordinator.data["latest"]
        key = self.entity_description.key
        value = row.get(self.entity_description.field)
        if key == "date":
            try:
                return date.fromisoformat(value)
            except (TypeError, ValueError):
                return None
        if key == "date_fr":
            try:
                return date.fromisoformat(row["date"]).strftime("%d/%m/%Y")
            except (KeyError, TypeError, ValueError):
                return None
        return value if isinstance(value, (int, float)) else None

    @property
    def extra_state_attributes(self):
        if self.entity_description.key != "index":
            return None
        history = self.coordinator.data["history"]
        latest = history[0]
        return {
            "last_reading_date": latest["date"],
            "last_reading_date_fr": date.fromisoformat(
                latest["date"]
            ).strftime("%d/%m/%Y"),
            "readings_count": len(history),
            "reading_type": latest.get("type"),
            "readings": [
                {
                    "date": reading["date"],
                    "date_fr": date.fromisoformat(
                        reading["date"]
                    ).strftime("%d/%m/%Y"),
                    "index": reading["index"],
                    "consumption": reading.get("consumption"),
                    "daily_consumption": reading.get("dailyCons"),
                }
                for reading in reversed(history)
            ],
        }
