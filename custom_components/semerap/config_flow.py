"""UI configuration for SEMERAP."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.config_entries import ConfigEntry, OptionsFlowWithReload
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .api import SemerapAuthError, SemerapClient, SemerapError
from .const import (
    CONF_NOTIFY_NEW_READINGS,
    CONF_PDC,
    DEFAULT_NOTIFY_NEW_READINGS,
    DOMAIN,
)


class SemerapConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Set up one SEMERAP metering point per config entry."""

    VERSION = 1

    def __init__(self) -> None:
        self._account_data: dict[str, Any] | None = None
        self._available_pdcs: dict[str, dict[str, Any]] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> SemerapOptionsFlow:
        """Create the options flow."""
        return SemerapOptionsFlow()

    async def async_step_user(self, user_input=None):
        """Authenticate an account and retrieve its metering points."""
        errors = {}
        if user_input is not None:
            username = user_input[CONF_USERNAME].strip()
            client = SemerapClient(
                async_get_clientsession(self.hass),
                username,
                user_input[CONF_PASSWORD],
            )
            try:
                pdcs = await client.pdcs()
                if not pdcs:
                    raise SemerapError("No metering point found")
            except SemerapAuthError:
                errors["base"] = "invalid_auth"
            except SemerapError:
                errors["base"] = "cannot_connect"
            else:
                self._account_data = {
                    CONF_USERNAME: username,
                    CONF_PASSWORD: user_input[CONF_PASSWORD],
                }
                self._available_pdcs = {
                    str(item["pdcRef"]): item
                    for item in pdcs
                    if item.get("pdcRef") is not None
                }
                if not self._available_pdcs:
                    errors["base"] = "cannot_connect"
                else:
                    return await self.async_step_select_meter()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_USERNAME): str,
                    vol.Required(CONF_PASSWORD): str,
                }
            ),
            errors=errors,
        )

    async def async_step_select_meter(self, user_input=None):
        """Let the user choose exactly one point from the authenticated account."""
        if self._account_data is None or not self._available_pdcs:
            return self.async_abort(reason="cannot_connect")

        errors = {}
        if user_input is not None:
            pdc = str(user_input.get(CONF_PDC, ""))
            if pdc not in self._available_pdcs:
                errors["base"] = "invalid_meter"
            else:
                # A PDC identifies one physical metering point. Do not allow it
                # to be configured twice through different customer accounts:
                # sensor unique IDs and its persistent archive are PDC-scoped.
                already_added = any(
                    str(entry.data.get(CONF_PDC, "")) == pdc
                    for entry in self.hass.config_entries.async_entries(DOMAIN)
                )
                if already_added:
                    return self.async_abort(reason="already_configured")

                await self.async_set_unique_id(
                    f"{self._account_data[CONF_USERNAME]}_{pdc}"
                )
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"SEMERAP {pdc}",
                    data={**self._account_data, CONF_PDC: pdc},
                )

        options = [
            {"value": pdc, "label": f"Point de comptage {pdc}"}
            for pdc in sorted(self._available_pdcs)
        ]
        return self.async_show_form(
            step_id="select_meter",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_PDC): SelectSelector(
                        SelectSelectorConfig(
                            options=options,
                            mode=SelectSelectorMode.DROPDOWN,
                        )
                    )
                }
            ),
            errors=errors,
        )

    async def async_step_reconfigure(self, user_input=None):
        """Allow the user to change account credentials manually."""
        entry = self._get_reconfigure_entry()
        errors = {}

        if user_input is not None:
            username = user_input[CONF_USERNAME].strip()
            password = user_input[CONF_PASSWORD]
            client = SemerapClient(
                async_get_clientsession(self.hass),
                username,
                password,
            )
            try:
                pdcs = await client.pdcs()
                if not any(
                    str(pdc.get("pdcRef")) == str(entry.data[CONF_PDC])
                    for pdc in pdcs
                ):
                    errors["base"] = "invalid_meter"
            except SemerapAuthError:
                errors["base"] = "invalid_auth"
            except SemerapError:
                errors["base"] = "cannot_connect"
            else:
                if not errors:
                    return self.async_update_reload_and_abort(
                        entry,
                        data_updates={
                            CONF_USERNAME: username,
                            CONF_PASSWORD: password,
                        },
                    )

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_USERNAME,
                        default=entry.data[CONF_USERNAME],
                    ): str,
                    vol.Required(CONF_PASSWORD): str,
                }
            ),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, object]
    ) -> config_entries.ConfigFlowResult:
        """Start the reauthentication flow."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, str] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Ask for new credentials and validate the configured metering point."""
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}

        if user_input is not None:
            username = user_input[CONF_USERNAME].strip()
            client = SemerapClient(
                async_get_clientsession(self.hass),
                username,
                user_input[CONF_PASSWORD],
            )
            try:
                pdcs = await client.pdcs()
                if not any(
                    str(pdc.get("pdcRef")) == str(entry.data[CONF_PDC])
                    for pdc in pdcs
                ):
                    raise SemerapError("Configured metering point was not found")
            except SemerapAuthError:
                errors["base"] = "invalid_auth"
            except SemerapError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates={
                        CONF_USERNAME: username,
                        CONF_PASSWORD: user_input[CONF_PASSWORD],
                    },
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_USERNAME,
                        default=entry.data[CONF_USERNAME],
                    ): str,
                    vol.Required(CONF_PASSWORD): str,
                }
            ),
            errors=errors,
        )


class SemerapOptionsFlow(OptionsFlowWithReload):
    """Manage optional SEMERAP behavior."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Manage new-reading notifications."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_NOTIFY_NEW_READINGS,
                        default=self.config_entry.options.get(
                            CONF_NOTIFY_NEW_READINGS,
                            DEFAULT_NOTIFY_NEW_READINGS,
                        ),
                    ): bool
                }
            ),
        )
