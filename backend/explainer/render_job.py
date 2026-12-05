# Handwritten by Tejas Nidhankar for CPE 551 group project, December 2026.
# Authors: Tejas Nidhankar (CPE 551 group project)
# Date: December 5, 2026
# Description: The RenderJob class: one video render on Cutscene, where it is (queued, working, done or failed),
#              and how to show and save it.


import re
import time
from typing import Any, Mapping


class RenderJob:
    """Stores the information and current status of a Cutscene render job."""

    # Fields that may be refreshed using a response from the status endpoint.
    STATUS_ATTRIBUTES = (
        "state",
        "progress",
        "position",
        "video_url",
        "page",
        "error",
    )

    # Matches progress values such as "42%" or "Rendering: 42 %".
    PROGRESS_PATTERN = re.compile(r"(\d+)\s*%")

    def __init__(
        self,
        job_id: str,
        state: str = "queued",
        model: str = "opus",
        speed: str = "quick",
        started: int | None = None,
        progress: str = "",
        position: int | None = None,
        video_url: str = "",
        page: str = "",
        error: str = "",
    ) -> None:
        """Create a render job; only job_id is required, everything else has a default."""
        self.job_id = job_id  # Cutscene's id for this render
        self.state = state  # "queued", "working", "completed" or "failed"
        self.model = model  # the Cutscene director that makes the film ("opus" or "fable")
        self.speed = speed  # "quick" (~20-30 min) or "studio" (~45-60 min)
        # when the render started, in whole seconds since 1970; "now" if not given
        self.started = int(time.time()) if started is None else started
        self.progress = progress  # Cutscene's progress text, e.g. "Rendering scene 3: 42%"
        self.position = position  # place in Cutscene's queue, None when unknown
        self.video_url = video_url  # URL of the rendered video, if available
        self.page = page  # URL of the film's page on Cutscene, if available
        self.error = error  # Error message, if the render failed

    def update(self, response: Mapping[str, Any]) -> None:
        """
        Apply available status information from a Cutscene response.

        Attributes absent from the response retain their existing values.
        """
        for attribute in self.STATUS_ATTRIBUTES:
            if attribute in response:
                setattr(self, attribute, response[attribute])

    def is_done(self) -> bool:
        """Check whether the render has finished and its video is available."""
        return self.state == "completed" and bool(self.video_url)

    def failed(self) -> bool:
        """Return True if the render process has failed."""
        return self.state == "failed"

    def percent(self) -> int:
        """Extract the render percentage and constrain it to the 0–100 range."""
        if self.is_done():
            return 100

        progress_text = str(self.progress or "")
        result = self.PROGRESS_PATTERN.search(progress_text)

        if result is None:
            return 0

        return min(int(result.group(1)), 100)

    def elapsed_text(self, now: float | None = None) -> str:
        """Format the time elapsed since submission into a readable string."""
        current_time = time.time() if now is None else now
        elapsed_minutes = max(0, int((current_time - self.started) / 60))

        hours, minutes = divmod(elapsed_minutes, 60)

        if hours:
            return f"{hours} h {minutes:02d} min"

        return f"{minutes} min"

    def summary(self) -> str:
        """Generate a short status message suitable for displaying in the app."""
        if self.failed():
            reason = self.error or "Unknown error"
            return f"Failed: {reason}"

        if self.is_done():
            return "Done"

        if self.state == "working":
            return f"Working, {self.percent()}%"

        if self.state == "queued":
            if self.position is not None:
                return f"Queued, #{self.position} in line"
            return "Queued"

        # Handles additional states returned by the Cutscene service.
        return self.state.capitalize()

    def to_dict(self) -> dict[str, Any]:
        """Convert the job into a dictionary for persistent storage."""
        return {
            "job_id": self.job_id,
            "state": self.state,
            "model": self.model,
            "speed": self.speed,
            "started": self.started,
            "progress": self.progress,
            "position": self.position,
            "video_url": self.video_url,
            "page": self.page,
            "error": self.error,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "RenderJob":
        """
        Reconstruct a RenderJob from stored data.

        Default values allow older saved records with missing optional
        attributes to be loaded.
        """
        return cls(
            job_id=data["job_id"],
            state=data.get("state", "queued"),
            model=data.get("model", "opus"),
            speed=data.get("speed", "quick"),
            started=data.get("started"),
            progress=data.get("progress", ""),
            position=data.get("position"),
            video_url=data.get("video_url", ""),
            page=data.get("page", ""),
            error=data.get("error", ""),
        )
