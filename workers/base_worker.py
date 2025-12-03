"""
Base worker class for Kafka consumers.
"""
import asyncio
import logging
import json
import signal
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from aiokafka import AIOKafkaConsumer
from aiokafka.errors import KafkaError
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.core.config import settings

logger = logging.getLogger(__name__)


class BaseWorker(ABC):
    """
    Base class for Kafka consumer workers.
    
    Provides common functionality:
    - Kafka consumer management
    - Error handling and retry logic
    - Graceful shutdown
    - Message processing loop
    """
    
    def __init__(
        self,
        topic: str,
        group_id: str,
        worker_name: str,
        max_retries: int = 3,
        retry_delay: int = 5
    ):
        """
        Initialize the base worker.
        
        Args:
            topic: Kafka topic to consume
            group_id: Consumer group ID
            worker_name: Name of this worker (for logging)
            max_retries: Maximum number of retries on failure
            retry_delay: Delay between retries in seconds
        """
        self.topic = topic
        self.group_id = group_id
        self.worker_name = worker_name
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        
        self.consumer: Optional[AIOKafkaConsumer] = None
        self.running = False
        self.shutdown_event = asyncio.Event()
        
        logger.info(f"Initialized worker: {self.worker_name}")
    
    async def start(self):
        """Start the Kafka consumer and processing loop."""
        try:
            # Create consumer
            self.consumer = AIOKafkaConsumer(
                self.topic,
                bootstrap_servers=settings.kafka_bootstrap_servers,
                group_id=self.group_id,
                value_deserializer=lambda m: json.loads(m.decode('utf-8')),
                auto_offset_reset='earliest',
                enable_auto_commit=True,
                max_poll_records=10
            )
            
            await self.consumer.start()
            self.running = True
            logger.info(f"{self.worker_name} started consuming from {self.topic}")
            
            # Setup signal handlers for graceful shutdown
            self._setup_signal_handlers()
            
            # Start processing loop
            await self._process_messages()
            
        except KafkaError as e:
            logger.error(f"{self.worker_name} Kafka error: {e}")
            raise
        except Exception as e:
            logger.error(f"{self.worker_name} unexpected error: {e}")
            raise
        finally:
            await self.stop()
    
    async def stop(self):
        """Stop the Kafka consumer gracefully."""
        if self.consumer:
            self.running = False
            await self.consumer.stop()
            logger.info(f"{self.worker_name} stopped")
    
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown."""
        def signal_handler(signum, frame):
            logger.info(f"{self.worker_name} received shutdown signal")
            self.shutdown_event.set()
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def _process_messages(self):
        """Main message processing loop."""
        try:
            async for message in self.consumer:
                if self.shutdown_event.is_set():
                    logger.info(f"{self.worker_name} shutting down...")
                    break
                
                try:
                    # Extract message data
                    event_data = message.value
                    logger.info(
                        f"{self.worker_name} processing message from "
                        f"partition {message.partition}, offset {message.offset}"
                    )
                    logger.debug(f"Message data: {event_data}")
                    
                    # Process message with retry logic
                    await self._process_with_retry(event_data)
                    
                except Exception as e:
                    logger.error(f"{self.worker_name} error processing message: {e}")
                    # Continue processing next message
                    continue
        
        except asyncio.CancelledError:
            logger.info(f"{self.worker_name} task cancelled")
        except Exception as e:
            logger.error(f"{self.worker_name} error in message loop: {e}")
    
    async def _process_with_retry(self, event_data: Dict[str, Any]):
        """
        Process a message with retry logic.
        
        Args:
            event_data: Event data dictionary
        """
        for attempt in range(self.max_retries):
            try:
                # Call the concrete worker's process method
                await self.process_message(event_data)
                logger.info(f"{self.worker_name} successfully processed message")
                return
                
            except Exception as e:
                logger.error(
                    f"{self.worker_name} processing attempt {attempt + 1}/{self.max_retries} failed: {e}"
                )
                
                if attempt < self.max_retries - 1:
                    # Wait before retrying
                    await asyncio.sleep(self.retry_delay)
                else:
                    # Final attempt failed
                    logger.error(f"{self.worker_name} all retry attempts exhausted")
                    await self.handle_failure(event_data, str(e))
    
    @abstractmethod
    async def process_message(self, event_data: Dict[str, Any]):
        """
        Process a single message. Must be implemented by concrete workers.
        
        Args:
            event_data: Event data dictionary
        """
        pass
    
    async def handle_failure(self, event_data: Dict[str, Any], error: str):
        """
        Handle message processing failure after all retries.
        
        Can be overridden by concrete workers for custom failure handling.
        
        Args:
            event_data: Event data that failed to process
            error: Error message
        """
        logger.error(f"{self.worker_name} permanent failure: {error}")
        logger.error(f"Failed event data: {event_data}")
        # Could publish to a dead-letter queue here


def run_worker(worker: BaseWorker):
    """
    Run a worker in an async event loop.
    
    Args:
        worker: Worker instance to run
    """
    async def _run():
        try:
            await worker.start()
        except KeyboardInterrupt:
            logger.info("Received keyboard interrupt")
        except Exception as e:
            logger.error(f"Worker failed: {e}")
        finally:
            await worker.stop()
    
    # Run the async function
    asyncio.run(_run())

