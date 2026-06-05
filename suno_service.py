import aiohttp
import asyncio
import logging
from config import SUNO_API_KEY, SUNO_BASE_URL

logger = logging.getLogger(__name__)

class SunoService:
    def __init__(self):
        self.api_key = SUNO_API_KEY
        self.base_url = SUNO_BASE_URL
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    async def generate_music(self, prompt, model="suno-v3.5"):
        """
        Submits a generation task to Suno API.
        Returns task_id.
        """
        if not self.api_key:
            logger.warning("SUNO_API_KEY not set. Using mock mode.")
            return "mock_task_id"

        url = f"{self.base_url}/audios/generations"
        payload = {
            "model": model,
            "prompt": prompt,
            "wait_audio": False
        }

        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(url, headers=self.headers, json=payload) as response:
                    if response.status != 200:
                        text = await response.text()
                        logger.error(f"Suno API error: {response.status} - {text}")
                        return None
                    data = await response.json()
                    return data.get("id")
            except Exception as e:
                logger.error(f"Suno API connection error: {e}")
                return None

    async def wait_for_completion(self, task_id, timeout=120):
        """
        Polls for task completion.
        Returns audio_url or None.
        """
        if task_id == "mock_task_id":
            await asyncio.sleep(5)
            # Short sample for mock snippet
            return "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3"

        url = f"{self.base_url}/tasks/{task_id}"
        start_time = asyncio.get_event_loop().time()

        async with aiohttp.ClientSession() as session:
            while asyncio.get_event_loop().time() - start_time < timeout:
                try:
                    async with session.get(url, headers=self.headers) as response:
                        if response.status == 200:
                            data = await response.json()
                            status = data.get("status")
                            if status == "completed":
                                # Usually result_data is a list
                                result_data = data.get("result_data", [])
                                if result_data:
                                    return result_data[0].get("audio_url")
                            elif status == "failed":
                                logger.error(f"Suno task failed: {data}")
                                return None
                        else:
                            logger.error(f"Suno API polling error: {response.status}")
                except Exception as e:
                    logger.error(f"Suno API polling connection error: {e}")

                await asyncio.sleep(5)

        logger.error(f"Suno task {task_id} timed out.")
        return None
