import base64
import json
from typing import Any

from openai import OpenAI

from calorie.models import (
    OpenAIProductCreationListResponseDTO,
    OpenAIProductListResponseDTO,
)
from calorie.openai_client.openai_schemas import (
    ITEMS_SCHEMA,
    UNKNOWN_TO_NUTRITION_SCHEMA,
)


class CalorieOpenAIClient:
    def __init__(self, client: OpenAI):
        self._client = client

    def image_to_items(
        self, image_bytes: bytes, mime: str, model: str
    ) -> OpenAIProductListResponseDTO:
        b64 = base64.b64encode(image_bytes).decode("utf-8")
        data_url = f"data:{mime};base64,{b64}"

        prompt = """
        You are extracting a handwritten food board with one or more sections.

        Task:
        1) Locate ALL sections on the board before extracting values, including sections below the first row.
           A section is a group of Ukrainian product column headers with its own person rows underneath.
           Sections can move or change size. Use spatial relationships, not fixed coordinates, marker colors, or visible grid lines.
        2) Within EACH section, identify its own person rows:
           - Row labeled 'М' = ye11ow_banana
           - Row labeled 'А' = kaminchyk
        3) For each product header in that section, read ONLY values under that header in the local labeled person rows.
           Do NOT carry product headers, person assignments, or values across section boundaries.
        4) Treat clearly empty cells as absent entries. Never fill them from neighboring cells or other sections.
           If both person cells under a product header are empty, skip that product.
           If all person cells in a section are empty, output no items for that section.

        Rules:
        - A cell can contain:
          - A single integer in grams (e.g., "40")
          - A sum of integers in grams written as math (e.g., "40+59" or "40+60+50")
        - If the cell contains math, keep it exactly as written (do NOT calculate it).
        - Output ONLY items that are clearly in grams (integers or integer sums).
        - If a product name, value, person association, or section boundary is unclear, skip the affected entry and describe the ambiguity in warnings. Do NOT guess.
        - Output each clearly populated cell separately. Do NOT merge or aggregate entries across sections, even if product names repeat.
        - Do NOT read totals or unrelated notes outside the section cells.
        - Return JSON strictly by schema.

        Illustrative example ONLY (do NOT copy these values into the result):
        Upper section:
          Headers: Молоко | Рис
          М:       100    | empty
          А:       empty  | 80
        A separate section below it:
          Headers: Банани
          М:       122+304
          А:       empty
        Expected output includes populated cells from BOTH sections:
        {
          "items": [
            {"user": "ye11ow_banana", "raw_name": "Молоко", "weight": "100"},
            {"user": "kaminchyk", "raw_name": "Рис", "weight": "80"},
            {"user": "ye11ow_banana", "raw_name": "Банани", "weight": "122+304"}
          ],
          "warnings": [],
          "unparsed": []
        }
        """

        # noinspection PyTypeChecker
        response = self._client.responses.create(
            model=model,
            input=[
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": prompt},
                        {"type": "input_image", "image_url": data_url},
                    ],
                }
            ],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "image_to_items",
                    "strict": True,
                    "schema": ITEMS_SCHEMA,
                }
            },
        )
        return OpenAIProductListResponseDTO.model_validate(
            self._response_to_json(response)
        )

    def user_text_to_items(
        self, user_text: str, model: str
    ) -> OpenAIProductListResponseDTO:
        prompt = f"""
        Parse user's text into food items with grams.

        Input format may contain multiple persons:
        - "А:" means kaminchyk
        - "М:" means ye11ow_banana
        Everything after a person tag belongs to that person until the next tag.

        Return items with:
        - raw_name: ONLY the base product/dish name for DB matching (remove size/flavor/brand/extra descriptors)

        Rules for raw_name:
        - Remove sizes/amounts: "30 см", "20 см", "1 л", "500 мл", "200 г", "грам 200", etc.
        - Remove brands: "кока кола", "coca-cola", "pepsi" -> canonical "кола"
        - Remove flavors/variants: "гавайська", "з шинкою", "кебаб курячий" -> canonical "кебаб"
        - Keep only the core noun (single base item). Examples:
          - "піца 30 см гавайська" -> canonical_name="піца"
          - "кебаб 20 см." -> canonical_name="кебаб"
          - "кока кола 1 л" -> canonical_name="кола"

        Convert quantities to grams and output ONLY grams:
        - liters/ml: assume 1 ml = 1 g (so 1 l = 1000 g)
        - pieces (e.g., 4 мандаринки): estimate edible grams
        - bowls/portions/half pizza: estimate grams

        Return ONLY JSON matching the schema. No extra text.

        USER_TEXT:
        {user_text}
        """

        # noinspection PyTypeChecker
        response = self._client.responses.create(
            model=model,
            input=[
                {"role": "user", "content": [{"type": "input_text", "text": prompt}]}
            ],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "text_to_items",
                    "strict": True,
                    "schema": ITEMS_SCHEMA,
                }
            },
        )
        return OpenAIProductListResponseDTO.model_validate(
            self._response_to_json(response)
        )

    def unknown_to_nutrition(
        self, raw_names: set[str], model: str
    ) -> OpenAIProductCreationListResponseDTO:
        joined = "\n".join([f"- {x}" for x in raw_names])

        prompt = f"""
            You are a nutrition assistant.
            For each raw_name, return a normalized Ukrainian product name (name_ua)
            and typical macros per 100g (kcal, protein, fat, carbs).
            New product name (name_ua) must be short and generic, removing any size, brand, flavor, or variant.
            If it is a drink, still return per 100g assuming 1 ml ≈ 1 g.
            Do not invent brands unless clearly indicated.
            Return ONLY JSON matching schema.
    
            RAW_NAMES:
            {joined}
        """

        # noinspection PyTypeChecker
        response = self._client.responses.create(
            model=model,
            input=[
                {"role": "user", "content": [{"type": "input_text", "text": prompt}]}
            ],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "unknown_to_nutrition",
                    "strict": True,
                    "schema": UNKNOWN_TO_NUTRITION_SCHEMA,
                }
            },
        )
        return OpenAIProductCreationListResponseDTO.model_validate(
            self._response_to_json(response)
        )

    @staticmethod
    def _response_to_json(response) -> dict[str, Any]:
        if hasattr(response, "output_text") and response.output_text:
            return json.loads(response.output_text)

        out = response.output[0].content[0]
        txt = getattr(out, "text", None) or getattr(out, "content", None)
        if isinstance(txt, str):
            return json.loads(txt)

        raise RuntimeError("Cannot parse OpenAI response JSON")
