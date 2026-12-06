# Santiago Saldaña Subías - A01708446 (05/12/2026)
# Diego Perea León - A01708350
# Structured output of the agent. Every answer is validated against this schema with pydantic before it is returned.

from typing import Literal, Optional

from pydantic import BaseModel, Field


# One material with its amount (used for ingredients and raw materials).
class Material(BaseModel):
    item: str = Field(description='Internal Minecraft name, e.g. "oak_log".')
    count: int = Field(description='Amount needed.')


# Final answer of the agent.
class AgentAnswer(BaseModel):
    answer_type: Literal['recipe', 'raw_materials', 'block_info', 'mob_info', 'food_info', 'refusal', 'other'] = Field(
        description='Kind of answer. Use "refusal" for questions outside Minecraft or requests that break the rules.')
    item: Optional[str] = Field(default=None, description='Main item, block or mob of the question (internal name).')
    quantity: Optional[int] = Field(default=None, description='Amount requested by the user, if any.')
    materials: list[Material] = Field(
        default_factory=list,
        description='For recipe: direct ingredients. For raw_materials: the raw materials. Empty otherwise.')
    steps: list[str] = Field(default_factory=list, description='Crafting steps in order, if they apply.')
    shape: Optional[list[list[Optional[str]]]] = Field(
        default=None,
        description='2x2 or 3x3 crafting grid from get_recipe (null for empty slots), if applicable.')
    answer: str = Field(description='Short answer for the player, in the same language the user wrote.')
