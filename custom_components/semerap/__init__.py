"""SEMERAP water consumption integration."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import SemerapClient
from .const import CONF_NOTIFY_NEW_READINGS, CONF_PDC, DOMAIN
from .coordinator import SemerapCoordinator

_LOGGER = logging.getLogger(__name__)
PLATFORMS = ["sensor"]
SERVICE_IMPORT = "import_readings"
IMPORT_SCHEMA = vol.Schema(
    {
        vol.Optional(CONF_PDC): str,
        vol.Required("readings"): vol.All([dict], vol.Length(min=1)),
    }
)

type SemerapConfigEntry = ConfigEntry[SemerapCoordinator]


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Register integration-wide services."""

    async def handle_import(call: ServiceCall) -> None:
        entries = [
            entry
            for entry in hass.config_entries.async_entries(DOMAIN)
            if entry.state is ConfigEntryState.LOADED
        ]
        pdc = call.data.get(CONF_PDC)
        if pdc is not None:
            entries = [
                entry for entry in entries
                if str(entry.data.get(CONF_PDC)) == str(pdc)
            ]

        if len(entries) != 1:
            raise HomeAssistantError(
                "SEMERAP meter not found or ambiguous; specify pdc_ref"
            )

        count = await entries[0].runtime_data.async_import_readings(
            call.data["readings"]
        )
        _LOGGER.info(
            "Imported %s historical SEMERAP readings for %s",
            count,
            entries[0].runtime_data.pdc,
        )

    hass.services.async_register(
        DOMAIN,
        SERVICE_IMPORT,
        handle_import,
        schema=IMPORT_SCHEMA,
    )
    return True


async def async_setup_entry(
    hass: HomeAssistant, entry: SemerapConfigEntry
) -> bool:
    """Set up one SEMERAP metering point."""
    client = SemerapClient(
        async_get_clientsession(hass),
        entry.data[CONF_USERNAME],
        entry.data[CONF_PASSWORD],
    )
    coordinator = SemerapCoordinator(
        hass,
        client,
        str(entry.data[CONF_PDC]),
        notify_new_readings=entry.options.get(CONF_NOTIFY_NEW_READINGS, True),
    )
    await coordinator.async_load_archive()
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: SemerapConfigEntry
) -> bool:
    """Unload a SEMERAP metering point."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
