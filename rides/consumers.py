
import json

from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async


class DriverRideConsumer(AsyncWebsocketConsumer):

    async def connect(self):
        user = self.scope["user"]

        if not user.is_authenticated:
            await self.close()
            return

        is_driver = await self.check_driver(user.id)

        if not is_driver:
            await self.close()
            return

        self.driver_group = f"driver_{user.id}"

        await self.channel_layer.group_add(
            self.driver_group,
            self.channel_name
        )

        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, "driver_group"):
            await self.channel_layer.group_discard(
                self.driver_group,
                self.channel_name
            )

    async def ride_request(self, event):
        await self.send(text_data=json.dumps({
            "type": "ride_request",
            "request_id": event["request_id"],
            "booking_id": event["booking_id"],
            "pickup": event["pickup"],
            "destination": event["destination"],
            "vehicle": event["vehicle"],
            "fare": event["fare"],
            "distance": event["distance"],
        }))

    @database_sync_to_async
    def check_driver(self, user_id):
        from drivers.models import DriverProfile

        try:
            driver = DriverProfile.objects.select_related(
                "user"
            ).get(user_id=user_id)

            return (
                driver.verification_status == "APPROVED"
                and driver.is_online
            )
        except DriverProfile.DoesNotExist:
            return False
