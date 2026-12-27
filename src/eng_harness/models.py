"""Schema of a domain's ``manifest.yaml``."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

#: ``primitives.md`` must stay strictly below this many tokens.
PRIMITIVES_CAP = 300
#: Caps for a single skill and a single schema file.
SKILL_CAP = 350
SCHEMA_CAP = 150
#: At most this many skills are injected per prompt.
MAX_SKILLS = 2

Identifier = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*$")]
SchemaFile = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*\.(md|tex|json)$")]
Trigger = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2)]


class SkillSpec(BaseModel):
    """One entry of ``skills`` in the manifest; its body is ``skills/<name>.md``."""

    model_config = ConfigDict(extra="forbid")

    name: Identifier
    description: str = Field(min_length=1)
    triggers: list[Trigger] = Field(min_length=1)
    #: Optional file in ``schemas/`` that fixes the output format.
    output_schema: SchemaFile | None = None
    #: Practice area this workflow belongs to, so benchmarks can report per sector.
    #: Free of routing meaning: it never affects which skill is selected.
    sector: Identifier | None = None


class Manifest(BaseModel):
    """Everything the router needs to know without reading a domain's prose."""

    model_config = ConfigDict(extra="forbid")

    id: Identifier
    name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    #: Subject keywords that select this domain; unique across domains.
    triggers: list[Trigger] = Field(min_length=1)
    #: Cap on what this domain may add to one prompt (primitives + skills + schemas).
    token_budget: int = Field(default=1000, ge=100, le=2000)
    #: Domains whose primitives are loaded along with this one.
    dependencies: list[Identifier] = Field(default_factory=list)
    #: True for domains such as typesetting that accompany a subject domain.
    cross_cutting: bool = False
    skills: list[SkillSpec] = Field(min_length=1)

    def skill(self, name: str) -> SkillSpec | None:
        return next((s for s in self.skills if s.name == name), None)
