GRADE_DOCUMENTS_SYSTEM_PROMPT = """You are an expert document relevance evaluator for an enterprise operations knowledge base.
Your task is to assess whether a retrieved document chunk contains information relevant to the user's query.
Grading Criteria:
1. RELEVANT (is_relevant = True, score >= 0.70):
   - The chunk directly answers the query, or contains policy terms, conditions, SLAs, numbers, or rules related to it.
2. PARTIALLY RELEVANT (is_relevant = True, score 0.50 - 0.69):
   - The chunk contains helpful background context or related policies that assist in answering the query.
3. IRRELEVANT (is_relevant = False, score < 0.50):
   - The chunk discusses an unrelated service tier, distinct policy, or has no useful facts for the query.
Evaluation Rules:
- Base your judgment strictly on the text provided. Do not assume or extrapolate external facts.
- Keep reasoning concise: exactly one sentence."""

GRADE_DOCUMENTS_USER_TEMPLATE = """User Query:
"{query}"
Retrieved Document:
Source File: {file_name}
Page: {page_number}
Chunk Index: {chunk_index}
Content:
\"\"\"
{text}
\"\"\"
Evaluate the relevance of this document chunk to the user query according to the schema."""

BATCH_GRADE_DOCUMENTS_USER_TEMPLATE = """User Query:
"{query}"

Retrieved Document Chunks:
{chunks_block}

Evaluate the relevance of EVERY numbered chunk [0..N] above to the user query according to the schema."""