"""Gemini embeddings with native SDK HTTP configuration."""

from google.genai.types import (
    EmbedContentConfig,
    HttpOptions,
)

from langchain_google_genai import (
    GoogleGenerativeAIEmbeddings,
)


class ConfigurableEmbeddings(
    GoogleGenerativeAIEmbeddings
):
    """Preserve embedding behavior and apply HTTP policy."""

    api_http_options: HttpOptions

    def _build_config(
        self,
        *args,
        **kwargs,
    ) -> EmbedContentConfig:

        config = super()._build_config(
            *args,
            **kwargs,
        )

        return config.model_copy(
            update={
                "http_options":
                self.api_http_options
            }
        )
