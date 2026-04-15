from typing import Optional, Dict, Any, Literal
from pydantic import BaseModel, Field, field_validator, ConfigDict

class MediaAsset(BaseModel):
    model_config = ConfigDict(frozen=True)  # Make it immutable like the original dataclass
    
    # Required
    src: str = Field(description="Source URL or path of the media asset")
    width: Optional[int] = Field(None, description="Width of the media asset in pixels")
    height: Optional[int] = Field(None, description="Height of the media asset in pixels")

    # Section classification
    section_l0: Optional[str] = Field(None, description="L0 section classification")
    section_l1: Optional[str] = Field(None, description="L1 section classification")

    # Media kind
    media_type: Literal["image", "video"] = Field("image", description="Type of media asset")

    # Extra metadata container (timestamps, source labels, etc.)
    meta: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    @field_validator("width", "height", mode="before")
    @classmethod
    def validate_dimensions(cls, v):
        """Validate that dimensions are positive integers if provided."""
        if v is not None:
            if not isinstance(v, int) or v <= 0:
                raise ValueError("Dimensions must be positive integers")
        return v

    @field_validator("src", mode="before")
    @classmethod
    def validate_src(cls, v):
        """Validate that src is not empty."""
        if not v or not isinstance(v, str) or not v.strip():
            raise ValueError("Source URL/path cannot be empty")
        return v.strip()

    def aspect_ratio(self) -> Optional[float]:
        """Calculate the aspect ratio of the media asset."""
        if self.width and self.height and self.width > 0 and self.height > 0:
            return self.width / self.height
        return None

    def orientation(self) -> str:
        """Determine the orientation of the media asset."""
        if not self.width or not self.height:
            return "unknown"
        if self.width == self.height:
            return "square"
        return "landscape" if self.width > self.height else "portrait"
