from typing import Dict, Type
from openai import AsyncOpenAI
import yaml
import json
from json import JSONDecodeError
import logging
from pydantic import BaseModel, ValidationError

from agentic_orchestration.utils.config import settings

logger = logging.getLogger(__name__)


class LLMService:
    def __init__(self) -> None:
        self.client = AsyncOpenAI(
            api_key=settings.llm.api_key.get_secret_value(),
            base_url=settings.llm.endpoint,
        )
        self.model = settings.llm.model
        self.embedding_model = settings.llm.embedding_model
        self.prompts = self._load_prompts()
        self.logger = logging.getLogger(f"{__name__}.LLMService")

    def _load_prompts(self) -> Dict[str, Dict[str, str]]:
        with open(settings.llm.prompts_file_path, "r") as f:
            return yaml.safe_load(f)

    def get_prompt(self, agent_name: str) -> tuple[str, str]:
        return self.prompts[agent_name]["system"], self.prompts[agent_name]["user"]

    async def llm_response(
        self,
        messages: list[Dict[str, str]],
        response_model: Type[BaseModel],
        temperature: float = settings.llm.temperature,
        max_tokens: int = settings.llm.max_tokens,
    ) -> BaseModel:
        try:
            schema = response_model.model_json_schema()
            response_format_model = {
                "type": "json_schema",
                "json_schema": {
                    "name": response_model.__name__,
                    "schema": schema,
                    "strict": True,
                },
            }
            logger.debug("LLM response format model: %s", response_format_model)
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_completion_tokens=max_tokens,
                temperature=temperature,
                response_format=response_format_model,
            )
        except Exception:
            self.logger.exception("LLM API call failed")
            raise
        logger.debug("LLM response: %s", response)
        content = response.choices[0].message.content
        if not content:
            self.logger.error("Empty response content from LLM")
            raise ValueError("Empty response content from LLM")

        try:
            parsed_data = json.loads(content)
        except JSONDecodeError:
            import re

            self.logger.warning(
                "LLM response is not plain JSON, trying to extract from ```json``` block if present"
            )
            pattern = r"```json\n(.*?)\n```"
            match = re.search(pattern, content, re.DOTALL)
            if not match:
                self.logger.error(
                    "Failed to parse JSON from LLM response; no ```json``` block found. "
                    f"Content: {content!r}"
                )
                raise

            fenced_json = match.group(1)
            try:
                parsed_data = json.loads(fenced_json)
            except JSONDecodeError:
                self.logger.error(
                    "Failed to parse JSON from fenced ```json``` block. "
                    f"Block: {fenced_json!r}"
                )
                raise

        try:
            validated_response = response_model.model_validate(parsed_data)
        except ValidationError:
            self.logger.error(
                "Failed to validate LLM response against %s",
                response_model.__name__,
            )
            raise

        self.logger.info(
            "Structured output generated successfully",
            extra={
                "model": self.model,
                "response_model": response_model.__name__,
                "tokens": response.usage.total_tokens if response.usage else None,
            },
        )

        return validated_response


llm_service = LLMService()
