import json
from enum import StrEnum
from ipaddress import IPv4Address
from pathlib import Path
from typing import Any

from pydantic import AnyUrl, BaseModel, field_validator, model_validator

DEFAULT_CONFIG_FILENAME = ".config.json"


class ApiSettings(BaseModel):
    host: str
    port: int
    workers: int
    debug: bool
    reload: bool
    with_gunicorn: bool
    cors_origins: list[str] = []


class GoogleWebCredentials(BaseModel):
    client_id: str
    project_id: str
    auth_uri: str
    token_uri: str
    auth_provider_x509_cert_url: str
    client_secret: str
    redirect_uris: list[str]
    javascript_origins: list[str]

    def are_configured(self) -> bool:
        return bool(self.client_id and self.client_secret)


class GoogleOAuth(BaseModel):
    web: GoogleWebCredentials


class GoogleSettings(BaseModel):
    oauth: GoogleOAuth
    email_service_credentials: dict[str, str]
    service_account_email: str | None = None

    @field_validator("service_account_email", mode="after")
    @classmethod
    def empty_service_account_email_to_none(cls, value: str | None) -> str | None:
        return value or None


class MistralAISettings(BaseModel):
    enabled: bool = False
    api_key: str | None = None

    @field_validator("api_key", mode="after")
    @classmethod
    def empty_api_key_to_none(cls, value: str | None) -> str | None:
        return value or None

    @model_validator(mode="after")
    def check_api_key_not_empty_when_enabled(self) -> "MistralAISettings":
        if self.enabled and not self.api_key:
            msg = "A Mistral AI API key must be provided when Mistral AI is enabled."
            raise ValueError(msg)
        return self


class OpenAISettings(BaseModel):
    enabled: bool = False
    api_key: str | None = None

    @field_validator("api_key", mode="after")
    @classmethod
    def empty_api_key_to_none(cls, value: str | None) -> str | None:
        return value or None

    @model_validator(mode="after")
    def check_api_key_not_empty_when_enabled(self) -> "OpenAISettings":
        if self.enabled and not self.api_key:
            msg = "An OpenAI API key must be provided when OpenAI is enabled."
            raise ValueError(msg)
        return self


class AIAgentSettings(BaseModel):
    base_url: str
    openai: OpenAISettings
    mistral_ai: MistralAISettings


class YoutubeSettings(BaseModel):
    enabled: bool = False
    api_keys: list[str] = []

    @model_validator(mode="after")
    def check_api_keys_not_empty_when_enabled(self) -> "YoutubeSettings":
        if self.enabled and len(self.api_keys) == 0:
            msg = "At least one Youtube API key must be provided when Youtube is enabled."
            raise ValueError(msg)
        return self


class SpotifyUserImportSettings(BaseModel):
    """
    Lets users authorize the Spotify app of a credential pair to import their saved shows.

    dashboard_client_id is the OAuth client the Spotify developer dashboard itself logs in with, and
    dashboard_sp_dc the sp_dc session cookie of the app owner, both used to add users to the app allowlist while
    the app is in development mode.
    """

    enabled: bool = False
    dashboard_client_id: str = ""
    dashboard_sp_dc: str = ""

    @model_validator(mode="after")
    def check_dashboard_credentials_not_empty_when_enabled(self) -> "SpotifyUserImportSettings":
        if self.enabled and (not self.dashboard_client_id or not self.dashboard_sp_dc):
            msg = "dashboard_client_id and dashboard_sp_dc must be provided when Spotify user import is enabled."
            raise ValueError(msg)
        return self


class SpotifyCredentialPair(BaseModel):
    """Credentials of a Spotify app, whose client_id is the app (project) id in the Spotify developer dashboard."""

    client_id: str
    client_secret: str
    user_import: SpotifyUserImportSettings = SpotifyUserImportSettings()


class SpotifySettings(BaseModel):
    enabled: bool = False
    credentials: list[SpotifyCredentialPair] = []

    @model_validator(mode="after")
    def check_credentials_not_empty_when_enabled(self) -> "SpotifySettings":
        if self.enabled and len(self.credentials) == 0:
            msg = "At least one Spotify credential pair must be provided when Spotify is enabled."
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def check_spotify_enabled_when_user_import_enabled(self) -> "SpotifySettings":
        if not self.enabled and any(credentials.user_import.enabled for credentials in self.credentials):
            msg = "Spotify must be enabled when Spotify user import is enabled."
            raise ValueError(msg)
        return self


class PatreonSettings(BaseModel):
    enabled: bool = False
    client_id: str = ""
    client_secret: str = ""
    use_vpn: bool = False

    @model_validator(mode="after")
    def check_credentials_not_empty_when_enabled(self) -> "PatreonSettings":
        if self.enabled and (not self.client_id or not self.client_secret):
            msg = "Both client_id and client_secret must be provided when Patreon is enabled."
            raise ValueError(msg)
        return self


class ProvidersSettings(BaseModel):
    youtube: YoutubeSettings
    spotify: SpotifySettings
    patreon: PatreonSettings


class PostgresSettings(BaseModel):
    ip_address: IPv4Address
    port: int
    user: str
    password: str
    database: str


class RabbitMQSettings(BaseModel):
    ip_address: IPv4Address
    port: int
    user: str
    password: str


class LogfireEnvironment(StrEnum):
    PROD = "prod"
    DEV = "dev"
    TEST = "test"


class LogfireSettings(BaseModel):
    enabled: bool
    token: str
    environment: LogfireEnvironment


class LogSettings(BaseModel):
    level: str
    show_traces: bool = False
    logfire: LogfireSettings


class WebsiteSettings(BaseModel):
    host: AnyUrl
    valid_domains: list[str]


class VpnSettings(BaseModel):
    enabled: bool
    wireguard_private_key: str
    wireguard_addresses: str
    server_country: str
    http_proxy_port: int


class CloudflareSettings(BaseModel):
    access_key_id: str
    secret_access_key: str
    account_id: str
    bucket_id: str
    backup_path: str


class ApplicationSettings(BaseModel):
    """
    Settings for the application.
    """

    api: ApiSettings
    ai_agent: AIAgentSettings
    google: GoogleSettings
    providers: ProvidersSettings
    postgres: PostgresSettings
    rabbitmq: RabbitMQSettings
    logging: LogSettings
    website: WebsiteSettings
    vpn: VpnSettings
    cloudflare: CloudflareSettings

    @classmethod
    def from_file(cls, file_path: str = DEFAULT_CONFIG_FILENAME) -> "ApplicationSettings":
        if not Path(file_path).exists():
            msg = f"Configuration file not found at {file_path}"
            raise FileNotFoundError(msg)

        with open(file_path, encoding="utf-8") as f:
            config: dict[str, Any] = json.load(f)

        providers_config = config.get("providers", {})
        providers_settings = ProvidersSettings(
            youtube=YoutubeSettings(**providers_config.get("youtube", {})),
            spotify=SpotifySettings(**providers_config.get("spotify", {})),
            patreon=PatreonSettings(**providers_config.get("patreon", {})),
        )

        ai_agent_config = config["ai_agent"]
        ai_agent_settings = AIAgentSettings(
            base_url=ai_agent_config["base_url"],
            openai=OpenAISettings(**ai_agent_config.get("openai", {})),
            mistral_ai=MistralAISettings(**ai_agent_config.get("mistral_ai", {})),
        )

        return cls(
            api=ApiSettings(**config["api"]),
            ai_agent=ai_agent_settings,
            google=GoogleSettings(**config["google"]),
            providers=providers_settings,
            postgres=PostgresSettings(**config["postgres"]),
            rabbitmq=RabbitMQSettings(**config["rabbitmq"]),
            logging=LogSettings(**config["logging"]),
            website=WebsiteSettings(**config["website"]),
            vpn=VpnSettings(**config["vpn"]),
            cloudflare=CloudflareSettings(**config["cloudflare"]),
        )
