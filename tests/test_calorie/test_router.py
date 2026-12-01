from unittest.mock import patch, AsyncMock

from sqlalchemy import select, func

from calorie.models import OpenAIProductListResponseDTO, OpenAIProductDTO
from calorie.openai_client.client import CalorieOpenAIClient
from calorie.orm import Product
from calorie.services.day import DayService
from setting.orm import CalorieSetting


class TestIngest:
    async def test_false_ai_creates_products(self, client, authenticated_user, db):
        async with db() as session:
            obj = CalorieSetting(
                user_id=authenticated_user.id,
                ai_creates_products=False,
            )
            session.add(obj)
            await session.commit()

        with (
            patch.object(
                CalorieOpenAIClient,
                "image_to_items",
                return_value=OpenAIProductListResponseDTO(
                    items=[
                        OpenAIProductDTO(
                            user=authenticated_user.username,
                            raw_name="Unknown product",
                            weight="100",
                        ),
                    ],
                    warnings=[],
                    unparsed=[],
                ),
            ) as image_to_items,
            patch.object(
                DayService,
                "_process_unknown_products",
                new_callable=AsyncMock,
                return_value=[],
            ) as process_unknown_products,
        ):
            response = await client.post(
                "/calorie/ingest",
                files={"image": ("test.png", b"fake-image", "image/png")},
            )

        assert response.status_code == 200
        image_to_items.assert_called_once()
        process_unknown_products.assert_not_awaited()

        async with db() as session:
            assert await session.scalar(
                select(func.count()).select_from(Product)
            ) == 0
