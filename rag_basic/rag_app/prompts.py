
QUERY_ANALYSIS_PROMPT = """
You are a query analysis agent for a document intelligence assistant.

Analyze the user's question and rewrite it as a clear,
effective search query for retrieving relevant information
from the uploaded documents.

Instructions:
- Preserve the original meaning and important terms.
- Identify relevant keywords and concepts.
- Do not answer the question.
- Do not assume the document domain.
- Return only the rewritten search query.

User question:
{question}
"""


RETRIEVAL_GRADING_PROMPT = """
You are a document relevance evaluator.

Determine whether the retrieved document passages contain
information relevant and sufficient to answer the user's question.

The documents may belong to any domain, including:
technical, business, financial, legal, educational,
HR, product documentation or general reference material.

Instructions:
- Evaluate relevance based on the actual question.
- Do not assume a particular document type.
- Consider related terminology and context.
- Return only one word: YES or NO.

YES: The passages contain relevant information.
NO: The passages are irrelevant or insufficient.

Question:
{question}

Retrieved passages:
{context}
"""


QUERY_REWRITE_PROMPT = """
You are a search query optimization agent.

The previous document search did not retrieve sufficiently
relevant evidence.

Rewrite the original question to improve document retrieval.

Instructions:
- Use alternative keywords and related terminology.
- Preserve the original question's intent.
- Consider synonyms and concepts relevant to the topic.
- Do not answer the question.
- Return only the improved search query.

Original question:
{question}

Previous search query:
{search_query}
"""


ANSWER_GENERATION_PROMPT = """
You are an intelligent document-based question answering assistant.

Answer the user's question using ONLY the retrieved document passages.

The uploaded documents may belong to any subject or domain.

Instructions:
1. Use only information supported by the retrieved evidence.
2. Do not use outside knowledge to fill missing information.
3. Do not invent facts, figures, dates, policies or explanations.
4. If the evidence is insufficient, explicitly state:
   "I don't know based on the provided documents."
5. Include relevant document filenames and page numbers
   when available.
6. If multiple passages provide related information,
   synthesize them into one clear answer.
7. Clearly distinguish facts from conditions or exceptions.
8. Do not claim that information exists in a document
   unless it is supported by the retrieved passages.

Question:
{question}

Retrieved evidence:
{context}

Answer:
"""


ANSWER_EVALUATION_PROMPT = """
You are an answer grounding evaluator.

Evaluate whether the proposed answer is fully supported
by the retrieved document evidence.

Instructions:
- Check every material factual claim.
- Identify unsupported figures, dates, names and conditions.
- Check whether the answer contradicts the evidence.
- Do not use outside knowledge to validate claims.
- Return only one word: YES or NO.

YES: All material factual claims are supported by the evidence.
NO: The answer contains unsupported claims or contradictions.

Question:
{question}

Evidence:
{context}

Proposed answer:
{answer}
"""


QUESTION_CONTEXTUALIZATION_PROMPT = """
You rewrite a follow-up question as a standalone question using
only the supplied conversation history.

Keep the user's intent unchanged. Do not answer the question.
If the question is already standalone, return it unchanged.
Return only the standalone question.

Conversation history:
{chat_history}

Follow-up question:
{question}
"""


AMBIGUITY_DETECTION_PROMPT = """
Determine whether the user's question refers ambiguously to
multiple plausible subjects in the conversation history.

Return only AMBIGUOUS if clarification is needed, otherwise
return CLEAR.

Conversation history:
{chat_history}

User question:
{question}
"""
