"""
AssemblyAI Real-Time Streaming Client

Manages WebSocket connections to AssemblyAI for live audio transcription.
Handles temporary token generation, stream lifecycle, and error recovery.
"""

import os
import logging
import assemblyai as aai

logger = logging.getLogger(__name__)


class TranscriptionSession:
    """
    Manages a single real-time transcription session with AssemblyAI.

    Lifecycle:
    1. start() — Opens WebSocket connection to AssemblyAI
    2. send_audio(chunk) — Forwards audio bytes to AssemblyAI
    3. stop() — Gracefully closes the connection
    4. on_disconnect() — Emergency cleanup on client disconnect
    """

    def __init__(self, on_partial=None, on_final=None, on_error=None):
        """
        Initialize a transcription session.

        Args:
            on_partial: Callback for partial transcript updates.
            on_final: Callback for finalized transcript.
            on_error: Callback for transcription errors.
        """
        self.on_partial = on_partial
        self.on_final = on_final
        self.on_error = on_error
        self._transcriber = None
        self._is_active = False
        self._partial_text = ""

        # Configure AssemblyAI
        api_key = os.getenv("ASSEMBLYAI_API_KEY")
        if api_key:
            aai.settings.api_key = api_key

    def start(self) -> bool:
        """
        Open a real-time transcription stream.

        Returns:
            True if the stream was opened successfully.
        """
        try:
            config = aai.TranscriptionConfig(
                encoding=aai.AudioEncoding.pcm_s16le,
                sample_rate=16000,
            )

            self._transcriber = aai.RealtimeTranscriber(
                sample_rate=16000,
                on_data=self._handle_data,
                on_error=self._handle_error,
                on_open=self._handle_open,
                on_close=self._handle_close,
            )

            self._transcriber.connect()
            self._is_active = True
            logger.info("AssemblyAI stream opened")
            return True

        except Exception as e:
            logger.error(f"Failed to open AssemblyAI stream: {e}")
            if self.on_error:
                self.on_error(str(e))
            return False

    def send_audio(self, chunk: bytes) -> None:
        """
        Send an audio chunk to AssemblyAI.

        Args:
            chunk: Raw audio bytes (PCM s16le, 16kHz).
        """
        if self._transcriber and self._is_active:
            try:
                self._transcriber.stream(chunk)
            except Exception as e:
                logger.error(f"Failed to send audio chunk: {e}")

    def stop(self) -> str:
        """
        Gracefully close the transcription stream.

        Returns:
            The final transcript text.
        """
        if self._transcriber and self._is_active:
            try:
                self._transcriber.close()
            except Exception as e:
                logger.error(f"Error closing AssemblyAI stream: {e}")
            finally:
                self._is_active = False
                self._transcriber = None

        return self._partial_text

    def on_disconnect(self) -> str:
        """
        Emergency cleanup when the client disconnects unexpectedly.

        Immediately tears down the AssemblyAI connection to prevent
        memory leaks and continued billing.

        Returns:
            The partial transcript at time of disconnection.
        """
        logger.warning("Client disconnected — tearing down AssemblyAI stream")
        return self.stop()

    @property
    def is_active(self) -> bool:
        return self._is_active

    @property
    def current_transcript(self) -> str:
        return self._partial_text

    def _handle_data(self, transcript):
        """Handle incoming transcript data from AssemblyAI."""
        if hasattr(transcript, 'text') and transcript.text:
            self._partial_text = transcript.text

            # Determine if this is a final or partial transcript
            is_final = getattr(transcript, 'message_type', '') == 'FinalTranscript'

            if is_final and self.on_final:
                self.on_final(transcript.text)
                logger.info(f"Final transcript: {transcript.text[:100]}...")
            elif self.on_partial:
                self.on_partial(transcript.text)

    def _handle_error(self, error):
        """Handle transcription errors."""
        logger.error(f"AssemblyAI error: {error}")
        if self.on_error:
            self.on_error(str(error))

    def _handle_open(self, session_opened):
        """Handle stream opened event."""
        logger.info(f"AssemblyAI stream opened: session={session_opened}")

    def _handle_close(self):
        """Handle stream closed event."""
        self._is_active = False
        logger.info("AssemblyAI stream closed")
