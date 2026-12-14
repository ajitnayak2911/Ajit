"""Conservative product-model validation for retrieved evidence."""

import re


MODEL_PATTERN = (
    r"[A-Za-z]{1,8}[-_]?\d{1,6}[A-Za-z]{0,3}"
)

FAMILY_PATTERN = (
    r"[A-Za-z][A-Za-z0-9_-]*"
    r"(?:\s+[A-Za-z][A-Za-z0-9_-]*){0,3}?"
)

PRODUCT_PATTERN = re.compile(
    r"\bProduct:\s*"
    rf"(?P<family>{FAMILY_PATTERN})"
    r"\s+"
    rf"(?P<model>{MODEL_PATTERN})"
    r"(?![\w-])",
    re.IGNORECASE,
)

SHARED_SCOPE_PATTERN = re.compile(
    r"\b(?:"
    r"example\s+product|"
    r"company[-\s]wide|"
    r"all\s+models|"
    r"both\s+models|"
    r"multiple\s+models|"
    r"other\s+models|"
    r"compatible\s+models|"
    r"all\s+products|"
    r"every\s+product|"
    r"every\s+machine|"
    r"every\s+\w+\s+beverage\s+machine|"
    r"regardless\s+of\s+(?:model|version)|"
    r"product\s+family|"
    r"product\s+range|"
    r"entire\s+range|"
    r"shared\s+policy|"
    r"universal|"
    r"series|"
    r"alternative\s+designation|"
    r"also\s+known\s+as|"
    r"marketed\s+as|"
    r"marketed\s+under|"
    r"alias|"
    r"company\s+refund\s+policy|"
    r"general\s+policy"
    r")\b",
    re.IGNORECASE,
)


def normalize_text(text):
    """Normalize case and whitespace for comparisons."""

    return " ".join(
        (text or "").split()
    ).casefold()


def extract_product_identity(context):
    """Return one explicit product identity, if available."""

    matches = {
        (
            normalize_text(match.group("family")),
            match.group("model").casefold(),
        )
        for match in PRODUCT_PATTERN.finditer(
            context or ""
        )
    }

    if len(matches) != 1:
        return None

    return next(iter(matches))


def extract_requested_models(question, family):
    """Extract explicitly named models for a product family."""

    family_parts = normalize_text(family).split()

    if not family_parts:
        return set()

    family_pattern = r"\s+".join(
        re.escape(part)
        for part in family_parts
    )

    pattern = re.compile(
        rf"(?<![\w-]){family_pattern}"
        r"(?:\s+|\s*[-\u2013\u2014]\s*)"
        rf"({MODEL_PATTERN})(?![\w-])",
        re.IGNORECASE,
    )

    return {
        match.group(1).casefold()
        for match in pattern.finditer(
            question or ""
        )
    }


def has_model_reference(text, model):
    """Check for a complete model identifier."""

    if not model:
        return False

    pattern = re.compile(
        rf"(?<![\w-]){re.escape(model)}(?![\w-])",
        re.IGNORECASE,
    )

    return bool(
        pattern.search(text or "")
    )


def normalize_model_for_comparison(model):
    """Normalize possible formatting variations only."""

    return re.sub(
        r"[-_]",
        "",
        (model or "").casefold(),
    )


def possible_formatting_variant(first, second):
    """
    Identify possible formatting variations.

    This does not establish semantic model equivalence.
    """

    if not first or not second:
        return False

    return (
        normalize_model_for_comparison(first)
        == normalize_model_for_comparison(second)
    )


def has_possible_model_reference(text, model):
    """Detect potentially equivalent identifier formatting."""

    if not model:
        return False

    candidates = re.finditer(
        rf"(?<![\w-])"
        rf"({MODEL_PATTERN})(?![\w-])",
        text or "",
        re.IGNORECASE,
    )

    return any(
        possible_formatting_variant(
            match.group(1),
            model,
        )
        for match in candidates
    )


def has_uncertain_scope(text):
    """Identify wording indicating uncertain applicability."""

    return bool(
        SHARED_SCOPE_PATTERN.search(text or "")
    )


def assess_document_scope(context, passage=""):
    """
    Assess stronger single-product scope indicators.

    This is a conservative heuristic, not proof of
    exclusive document applicability.
    """

    identity = extract_product_identity(context)

    if identity is None:

        return (
            False,
            "Missing or ambiguous product identity",
        )

    combined = normalize_text(
        (context or "") + "\n" + (passage or "")
    )

    if has_uncertain_scope(combined):

        return (
            False,
            "Potential broader applicability or alias",
        )

    family, model = identity

    product_name = f"{family} {model}"

    product_reference = (
        rf"(?<![\w-])"
        rf"{re.escape(product_name)}"
        rf"(?![\w-])"
    )

    normalized_context = normalize_text(context)

    declaration = re.search(
        r"\bproduct:",
        normalized_context,
    )

    title_region = (
        normalized_context[:declaration.start()]
        if declaration
        else ""
    )

    title_pattern = (
        product_reference
        + r"\s*"
        + r"(?:[-\u2013\u2014]\s*)?"
        + r"(?:"
        + r"technical\s+manual|"
        + r"product\s*&\s*installation\s+guide|"
        + r"product\s+manual|"
        + r"installation\s+guide|"
        + r"user\s+manual|"
        + r"user\s+guide"
        + r")\b"
    )

    title_matches = bool(
        re.search(
            title_pattern,
            title_region,
        )
    )

    exclusive_pattern = (
        r"\b(?:applies|applicable)\s+"
        r"(?:exclusively|only)\s+to\s+"
        + product_reference
    )

    explicit_scope = bool(
        re.search(
            exclusive_pattern,
            normalized_context,
        )
    )

    if title_matches:

        return (
            True,
            "Product title and declaration agree",
        )

    if explicit_scope:

        return (
            True,
            "Explicit single-product applicability",
        )

    return (
        False,
        "Insufficient single-product scope indicators",
    )


def has_explicit_model_mismatch(question, document):
    """
    Identify narrow product-model conflicts.

    Preserve evidence when identity, scope or model
    applicability is uncertain.
    """

    metadata = document.metadata

    context = metadata.get("document_context", "") or ""

    passage = document.page_content or ""

    identity = extract_product_identity(context)

    if identity is None:
        return False

    family, declared_model = identity

    requested_models = extract_requested_models(
        question,
        family,
    )

    if not requested_models:
        return False

    # Preserve exact requested model matches.
    if declared_model in requested_models:
        return False

    # Preserve possible formatting variations.
    if any(
        possible_formatting_variant(
            declared_model,
            model,
        )
        for model in requested_models
    ):
        return False

    # Preserve abbreviated model comparisons.
    if has_model_reference(question, declared_model):
        return False

    if has_possible_model_reference(
        question,
        declared_model,
    ):
        return False

    # Require stronger document scope indicators.
    strong_scope, _ = assess_document_scope(
        context,
        passage,
    )

    if not strong_scope:
        return False

    combined_text = context + "\n" + passage

    # Preserve evidence mentioning a requested model,
    # including possible identifier formatting variants.
    if any(
        has_model_reference(combined_text, model)
        or has_possible_model_reference(
            combined_text,
            model,
        )
        for model in requested_models
    ):
        return False

    # Preserve documents mentioning additional models.
    mentioned_models = extract_requested_models(
        combined_text,
        family,
    )

    if mentioned_models - {declared_model}:
        return False

    return True


def filter_entity_mismatches(question, documents):
    """
    Remove narrow model mismatches.

    Preserve retained document objects and retrieval order.
    """

    return [
        document
        for document in documents
        if not has_explicit_model_mismatch(
            question,
            document,
        )
    ]
