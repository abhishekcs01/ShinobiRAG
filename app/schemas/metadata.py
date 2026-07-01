"""Normalized metadata schema for documents and chunks."""

from enum import Enum

from pydantic import BaseModel, Field, field_validator


class DocumentCategory(str, Enum):
    """High-level content categories in the Naruto knowledge base."""

    CHARACTER = "character"
    CLAN = "clan"
    VILLAGE = "village"
    JUTSU = "jutsu"
    ARC = "arc"
    ORGANIZATION = "organization"
    TAILED_BEAST = "tailed_beast"
    BATTLE = "battle"
    TIMELINE = "timeline"
    EPISODE = "episode"
    KEKKEI_GENKAI = "kekkei_genkai"
    SUMMONING = "summoning"
    KAGE = "kage"
    RELATIONSHIP = "relationship"
    WEAPON = "weapon"
    NATURE_TRANSFORMATION = "nature_transformation"
    TITLE_ALIAS = "title_alias"
    MOVIE = "movie"
    GENERAL = "general"


class DataSource(str, Enum):
    """Origin of a document."""

    FANDOM_WIKI = "fandom_wiki"
    NARUTOPEDIA = "narutopedia"
    SEED = "seed"


class ChunkMetadata(BaseModel):
    """Metadata attached to every chunk for filtering and attribution."""

    title: str
    category: DocumentCategory = DocumentCategory.GENERAL
    arc: str | None = None
    character: str | None = None
    clan: str | None = None
    village: str | None = None
    organization: str | None = None
    source: DataSource = DataSource.SEED
    url: str | None = None
    aliases: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)

    @field_validator("tags", "aliases", mode="before")
    @classmethod
    def _normalize_list_fields(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [t.strip() for t in value.split(",") if t.strip()]
        return list(value)

    def matches_filter(self, filters: "MetadataFilter") -> bool:
        """Return True if this metadata satisfies all non-empty filter fields."""
        if filters.category and self.category != filters.category:
            return False
        if filters.village and (
            not self.village or filters.village.lower() not in self.village.lower()
        ):
            return False
        if filters.character and (
            not self.character or filters.character.lower() not in self.character.lower()
        ):
            return False
        if filters.clan and (not self.clan or filters.clan.lower() not in self.clan.lower()):
            return False
        if filters.organization and (
            not self.organization or filters.organization.lower() not in self.organization.lower()
        ):
            return False
        if filters.source and self.source != filters.source:
            return False
        if filters.arc and (not self.arc or filters.arc.lower() not in self.arc.lower()):
            return False
        return True


class MetadataFilter(BaseModel):
    """Optional filters applied during retrieval."""

    category: DocumentCategory | None = None
    village: str | None = None
    character: str | None = None
    clan: str | None = None
    organization: str | None = None
    source: DataSource | None = None
    arc: str | None = None

    def is_empty(self) -> bool:
        return not any(
            [
                self.category,
                self.village,
                self.character,
                self.clan,
                self.organization,
                self.source,
                self.arc,
            ]
        )
