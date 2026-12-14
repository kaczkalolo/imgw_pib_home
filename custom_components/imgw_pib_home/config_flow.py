"""Config flow and options flow for IMGW-PIB Home Weather & Radar."""

from __future__ import annotations

import logging
from typing import Any

from aiohttp import ClientError
import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_LATITUDE, CONF_LOCATION, CONF_LONGITUDE
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    LocationSelector,
    LocationSelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
)

from .api import ImgwApiError, ImgwHomeApiClient
from .const import (
    CONF_INCLUDE_FORECAST,
    CONF_INCLUDE_HYDRO,
    CONF_LOCATION_NAME,
    CONF_RADAR_ZOOM,
    CONF_TERYT,
    CONF_UPDATE_INTERVAL,
    DEFAULT_INCLUDE_FORECAST,
    DEFAULT_INCLUDE_HYDRO,
    DEFAULT_RADAR_ZOOM,
    DEFAULT_UPDATE_INTERVAL,
    DOMAIN,
    MAX_RADAR_ZOOM,
    MIN_RADAR_ZOOM,
)

_LOGGER = logging.getLogger(__name__)


class ImgwHomeConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for IMGW-PIB Home Weather & Radar."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> ImgwHomeOptionsFlow:
        """Return the options flow handler."""
        return ImgwHomeOptionsFlow(config_entry)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial configuration step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            location = user_input[CONF_LOCATION]
            latitude = round(float(location[CONF_LATITUDE]), 6)
            longitude = round(float(location[CONF_LONGITUDE]), 6)
            location_name = (
                user_input.get(CONF_LOCATION_NAME)
                or self.hass.config.location_name
                or "Dom"
            ).strip()
            teryt = (user_input.get(CONF_TERYT) or "").strip() or None
            include_hydro = bool(
                user_input.get(CONF_INCLUDE_HYDRO, DEFAULT_INCLUDE_HYDRO)
            )
            include_forecast = bool(
                user_input.get(CONF_INCLUDE_FORECAST, DEFAULT_INCLUDE_FORECAST)
            )
            radar_zoom = int(user_input.get(CONF_RADAR_ZOOM, DEFAULT_RADAR_ZOOM))

            unique_id = f"{latitude:.4f}_{longitude:.4f}"
            await self.async_set_unique_id(unique_id)
            self._abort_if_unique_id_configured()

            session = async_get_clientsession(self.hass)
            client = ImgwHomeApiClient(
                session=session,
                latitude=latitude,
                longitude=longitude,
                teryt=teryt,
                include_hydro=include_hydro,
                include_forecast=include_forecast,
            )

            try:
                await client.async_fetch_all()
            except (ClientError, TimeoutError, ImgwApiError):
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected error during IMGW-PIB setup")
                errors["base"] = "unknown"
            else:
                return self.async_create_entry(
                    title=location_name,
                    data={
                        CONF_LOCATION_NAME: location_name,
                        CONF_LATITUDE: latitude,
                        CONF_LONGITUDE: longitude,
                        CONF_TERYT: teryt,
                        CONF_INCLUDE_HYDRO: include_hydro,
                        CONF_INCLUDE_FORECAST: include_forecast,
                        CONF_RADAR_ZOOM: radar_zoom,
                        CONF_UPDATE_INTERVAL: DEFAULT_UPDATE_INTERVAL,
                    },
                )

        default_lat = self.hass.config.latitude or 52.2297
        default_lon = self.hass.config.longitude or 21.0122
        default_name = self.hass.config.location_name or "Dom"

        schema = vol.Schema(
            {
                vol.Required(CONF_LOCATION_NAME, default=default_name): TextSelector(
                    TextSelectorConfig()
                ),
                vol.Required(
                    CONF_LOCATION,
                    default={
                        CONF_LATITUDE: default_lat,
                        CONF_LONGITUDE: default_lon,
                    },
                ): LocationSelector(LocationSelectorConfig(radius=False)),
                vol.Optional(CONF_TERYT, default=""): TextSelector(
                    TextSelectorConfig()
                ),
                vol.Required(
                    CONF_INCLUDE_HYDRO, default=DEFAULT_INCLUDE_HYDRO
                ): BooleanSelector(),
                vol.Required(
                    CONF_INCLUDE_FORECAST, default=DEFAULT_INCLUDE_FORECAST
                ): BooleanSelector(),
                vol.Required(
                    CONF_RADAR_ZOOM, default=DEFAULT_RADAR_ZOOM
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_RADAR_ZOOM,
                        max=MAX_RADAR_ZOOM,
                        step=1,
                        mode=NumberSelectorMode.SLIDER,
                    )
                ),
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
        )


class ImgwHomeOptionsFlow(OptionsFlow):
    """Handle options flow for IMGW-PIB Home Weather & Radar."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize options flow."""
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the integration options."""
        if user_input is not None:
            teryt = (user_input.get(CONF_TERYT) or "").strip() or None
            return self.async_create_entry(
                title="",
                data={
                    CONF_TERYT: teryt,
                    CONF_INCLUDE_HYDRO: bool(user_input[CONF_INCLUDE_HYDRO]),
                    CONF_INCLUDE_FORECAST: bool(user_input[CONF_INCLUDE_FORECAST]),
                    CONF_RADAR_ZOOM: int(user_input[CONF_RADAR_ZOOM]),
                    CONF_UPDATE_INTERVAL: int(user_input[CONF_UPDATE_INTERVAL]),
                },
            )

        opts = {**self._config_entry.data, **self._config_entry.options}
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_TERYT, default=opts.get(CONF_TERYT) or ""
                ): TextSelector(TextSelectorConfig()),
                vol.Required(
                    CONF_INCLUDE_HYDRO,
                    default=opts.get(CONF_INCLUDE_HYDRO, DEFAULT_INCLUDE_HYDRO),
                ): BooleanSelector(),
                vol.Required(
                    CONF_INCLUDE_FORECAST,
                    default=opts.get(CONF_INCLUDE_FORECAST, DEFAULT_INCLUDE_FORECAST),
                ): BooleanSelector(),
                vol.Required(
                    CONF_RADAR_ZOOM,
                    default=opts.get(CONF_RADAR_ZOOM, DEFAULT_RADAR_ZOOM),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_RADAR_ZOOM,
                        max=MAX_RADAR_ZOOM,
                        step=1,
                        mode=NumberSelectorMode.SLIDER,
                    )
                ),
                vol.Required(
                    CONF_UPDATE_INTERVAL,
                    default=opts.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL),
                ): NumberSelector(
                    NumberSelectorConfig(
                        min=5,
                        max=60,
                        step=5,
                        mode=NumberSelectorMode.SLIDER,
                    )
                ),
            }
        )

        return self.async_show_form(step_id="init", data_schema=schema)
